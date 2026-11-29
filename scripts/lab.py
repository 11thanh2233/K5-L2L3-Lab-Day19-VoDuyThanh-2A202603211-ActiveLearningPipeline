"""Tạo lô gán nhãn, chạy QC, đóng gói Colab, đánh giá và nộp bài."""
import base64
import hashlib
import json
import re
import shutil
from contextlib import nullcontext
from html import escape
from pathlib import Path

from boxes import CLASSES, MIN_CONF, iou, parse_xml, read_xml, validate, xml_text, yolo_text
from common import (BATCHES, FRAME, ROOT, SPLITS, LabError, Parser, atomic_write, check_split_code,
                    check_workdir, csv_delimiter, csv_text, ids_text, json_text, load_frames,
                    read_csv, read_ids, read_json, read_utf8, run_cli,
                    write_text, write_zip)
from pick import ROUND_MODELS, prior_picks, round_path, validate_picks
from predictions import (MODELS, REFERENCE, SOURCES, freeze_lock, frozen_test, load_model,
                         prediction_checkpoint, write_frozen_test)

EDITOR_SLOT = "/*__DAY19_DATA__*/null"
BATCH_FIELDS = ("batch", "frames_selected", "frames_reviewed", "flagged_frames", "model_source",
                "decision", "example_frame", "reason")
DECISIONS = ("Release", "Rework", "Hold")
COLAB_SOURCES = ("scripts/boxes.py", "scripts/common.py", "scripts/lab.py", "scripts/pick.py",
                 "scripts/predictions.py", "scripts/split.py", "scripts/student_split.py",
                 "notebooks/day19_training.py")
EVAL_FIELDS = ("model", "model_source", "label", "test_frames", "test_sha256", "tp", "fp", "fn",
               "precision", "recall", "miss_rate", "fp_examples", "fn_examples")
ERROR_FIELDS = ("model", "frame", "label", "error", "x1", "y1", "x2", "y2")
REPORT_PROMPTS = (
    "Hai số cặp bị chia cắt", "Vì sao frame gần nhau gây leakage", "Test đã duyệt và ví dụ QC",
    "Seed đã duyệt và đủ điều kiện train/validation", "R1", "R2", "Số frame test dùng chung",
    "M0", "M1", "M2", "Lỗi theo ID và nhận xét về miss rate", "Lý do dừng",
)
IOU_THRESHOLD = 0.50
IDENTIFIER = re.compile(
    r"(?i)(?<![\w./-])[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:/[U]sers/|[A-Z]:[\\/][U]sers[\\/])"
    r"|(?:sk|ghp|github_pat|xox[baprs])[-_][a-z0-9_-]{10,}"
    r"|(?<!\d)(?:\+84|0)\d{8,10}(?!\d)"
)


def batch_spec(root, buckets, name):
    if name == "test":
        return sorted(buckets["test"]), root / "data/drafts/test.xml", "coco"
    if name == "seed":
        return sorted(buckets["seed_train"] + buckets["seed_val"]), root / "data/drafts/seed.xml", "coco"
    directory = round_path(root, name)
    if not (directory / "picked.txt").is_file():
        raise LabError(f"Thiếu picked.txt của {name}. Chạy scripts/pick.py --round {name} trước."
                       + (" Chỉ định ZIP M2 có dự đoán pool." if name == "r3" else ""))
    frames = load_frames(root)
    previous = prior_picks(root, name, frames, buckets["pool"])
    names = read_ids(directory / "picked.txt")
    validate_picks(frames, buckets["pool"], previous, names)
    meta = read_json(directory / "meta.json")
    if (not isinstance(meta, dict) or meta.get("model") != ROUND_MODELS[name]
            or meta.get("schema_version") != 1 or meta.get("model_source") not in SOURCES):
        raise LabError(f"Thiếu nguồn model hợp lệ cho {name}. Tạo lại lô bằng pick.py.")
    return sorted(names), directory / "prelabels.xml", meta["model_source"]


def make_batch(root, name):
    from split import load_split

    names, draft, _ = batch_spec(root, load_split(root), name)
    images = read_xml(draft)
    if validate(images, names, near_duplicates=False):
        raise LabError(f"Pre-label của lô {name} sai định dạng. Tạo lại lô hoặc dùng tệp của lớp.")
    template = (root / "scripts/editor.html").read_text(encoding="utf-8-sig")
    if template.count(EDITOR_SLOT) != 1:
        raise LabError("Mẫu editor không hợp lệ. Dùng lại scripts/editor.html của lớp.")
    payload = []
    directory = root / "out/batches" / name
    image_dir = directory / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    for frame in names:
        labels = images[frame]
        path = root / "data/images" / frame
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        payload.append({"name": frame, "width": labels.width, "height": labels.height,
                        "image": f"data:image/jpeg;base64,{data}",
                        "boxes": [{"label": box.label, **dict(zip(("x1", "y1", "x2", "y2"), box.coords))}
                                  for box in labels.boxes]})
        shutil.copyfile(path, image_dir / frame)
    for path in image_dir.glob("*.jpg"):
        if path.name not in images:
            path.unlink()
    data = json.dumps({"batch": name, "classes": CLASSES, "frames": payload},
                      ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    write_text(directory / "prelabels.xml", xml_text(images, source="auto"))
    write_text(directory / "frames.txt", ids_text(names))
    write_text(directory / f"{name}.html", template.replace(EDITOR_SLOT, data))
    print(f"Lô {name} có {len(names)} ảnh. Mở out/batches/{name}/{name}.html hoặc dùng thư mục images để tạo task CVAT.")


def batches_table(root, missing_ok=False, refresh=None):
    path = root / "submission/BATCHES.csv"
    if not path.exists() and missing_ok:
        return {}
    result = {}
    for row in read_csv(path, BATCH_FIELDS):
        name = row["batch"]
        if name not in BATCHES or name in result:
            raise LabError("BATCHES.csv có tên lô sai hoặc trùng. Giữ một dòng cho mỗi lô.")
        if row["decision"] and row["decision"] not in DECISIONS:
            raise LabError(f"Quyết định lô {name} cần là Release, Rework hoặc Hold. Sửa BATCHES.csv.")
        counts = ("frames_selected", "frames_reviewed", "flagged_frames")
        if ((name != refresh and (
                any(row[key] and not re.fullmatch(r"[0-9]{1,3}", row[key]) for key in counts)
                or row["model_source"] not in ("", "coco", *SOURCES)))
                or (row["example_frame"] and not FRAME.fullmatch(row["example_frame"]))):
            raise LabError(f"Dòng {name} trong BATCHES.csv có số liệu, nguồn model hoặc ID chưa đúng. "
                           "Sửa dòng này theo SUBMISSION.md.")
        result[name] = row
    return result


def fill_batches(root, name, model_source, result, names):
    path = root / "submission/BATCHES.csv"
    delimiter = csv_delimiter(read_utf8(path)) if path.exists() else ","
    table = batches_table(root, missing_ok=True, refresh=name)
    row = table.setdefault(name, dict.fromkeys(BATCH_FIELDS, ""))
    row["batch"] = name
    row.update(frames_selected=str(result["expected_count"]), frames_reviewed=str(result["reviewed_count"]),
               flagged_frames=str(flagged_reviewed(result, names)), model_source=model_source)
    content = csv_text(BATCH_FIELDS, (table[batch] for batch in BATCHES if batch in table), delimiter, "\r\n")
    atomic_write(path, content.encode("utf-8-sig"))
    print("Đã cập nhật số liệu và nguồn. Kiểm tra quyết định và ID trong submission/BATCHES.csv.")


def recheck_samples(names, flagged):
    remaining = sorted(set(names) - flagged.keys())
    if len(remaining) <= 3:
        return remaining
    return [remaining[0], remaining[len(remaining) // 2], remaining[-1]]


def flagged_reviewed(qc, names):
    return len(qc["flagged"].keys() & set(names[:qc["reviewed_count"]]))


def quality_control(root, name, input_path, reviewed=None, fill=False, allow_shrink=False):
    from split import load_split

    names, _, model_source = batch_spec(root, load_split(root), name)
    with (freeze_lock(root) if name == "test" else nullcontext()):
        result = review_labels(root, name, input_path, reviewed, names, allow_shrink)
        if fill:
            saved = read_qc(root, name, names) if result["flagged"] and name == "test" and (
                root / "out/frozen/test.xml").exists() else result
            fill_batches(root, name, model_source, saved, names)
    if result["flagged"]:
        raise LabError(f"QC có cờ ở {len(result['flagged'])} ảnh. Sửa nhãn, xuất lại XML và chạy qc lần nữa.")
    return result


def reviewed_prefix(images, names, reviewed):
    if reviewed is not None and not 1 <= reviewed <= len(names):
        raise LabError(f"--reviewed cần từ 1 đến {len(names)}. Duyệt theo thứ tự ID ảnh.")
    ticks = [images[name].reviewed for name in names if name in images]
    if not any(tick is not None for tick in ticks):
        if reviewed is None:
            raise LabError("XML thiếu dấu đã duyệt. Thêm --reviewed N với số frame đã duyệt liên tiếp từ đầu lô.")
        return reviewed
    if None in ticks or len(ticks) != len(names):
        raise LabError("XML thiếu dấu duyệt hoặc thiếu ảnh. Mở đúng lô và tải lại toàn bộ XML từ editor.")
    count = ticks.index(False) if False in ticks else len(ticks)
    if not count:
        raise LabError(f"Cần duyệt liên tiếp từ đầu lô. Kiểm tra và đánh dấu Đã duyệt ở {names[count]}, "
                       "rồi tải lại XML.")
    if any(ticks[count:]):
        print(f"QC chỉ tính {count} dấu duyệt liên tiếp. Kiểm tra và đánh dấu Đã duyệt ở {names[count]}, "
              "rồi tải lại XML để tính thêm frame.")
    if reviewed is not None and reviewed > count:
        raise LabError(f"--reviewed vượt {count} dấu duyệt liên tiếp. Duyệt tiếp {names[count]} "
                       "hoặc giảm --reviewed rồi chạy lại.")
    return count if reviewed is None else reviewed


def review_labels(root, name, input_path, reviewed, names, allow_shrink):
    images = read_xml(input_path)
    if images.keys() - set(names):
        raise LabError("XML có ảnh ngoài lô. Chọn đúng XML của lô rồi chạy lại QC.")
    count = reviewed_prefix(images, names, reviewed)
    prefix = names[:count]
    if set(images) not in (set(names), set(prefix)):
        raise LabError("XML thiếu ảnh hoặc sai phần đầu đã duyệt. Xuất lại XML từ đúng lô.")
    # Saved label XML keeps the canonical CVAT format used by packs and earlier submissions.
    images = {frame: images[frame] for frame in prefix}
    for image in images.values():
        image.reviewed = None
    qc_path = root / "out/qc" / f"{name}.json"
    result = {"batch": name, "status": "failed", "expected_count": len(names), "reviewed_count": count,
              "flagged": {}, "recheck": [], "accepted_sha256": None}
    frozen_path = root / "out/frozen/test.xml"
    keep_frozen_qc = name == "test" and frozen_path.exists()
    if keep_frozen_qc and count < len(read_xml(frozen_path)) and not allow_shrink:
        raise LabError("Bản test đã chốt có nhiều frame hơn. Duyệt đủ như trước hoặc thêm --allow-shrink "
                       "nếu muốn chốt ít frame hơn trước khi mở dự đoán.")
    errors = validate(images, prefix)
    result["flagged"] = errors
    result["recheck"] = recheck_samples(prefix, errors)
    for frame, reasons in errors.items():
        print(f"{frame}: {', '.join(reasons)}")
    if result["recheck"]:
        print(f"Xem lại các frame: {', '.join(result['recheck'])}.")
    if errors:
        if not keep_frozen_qc:
            data = xml_text(images)
            result["reviewed_sha256"] = hashlib.sha256(data.encode("utf-8")).hexdigest()
            write_text(root / "out/reviewed" / f"{name}.xml", data)
            write_text(qc_path, json_text(result))
        return result
    data = xml_text(images)
    if name == "test":
        # Refusing a changed test leaves the previous valid QC evidence available.
        replaced = write_frozen_test(root, data.encode("utf-8"))
        print("Đã cập nhật bản test chốt." if replaced else "Đã chốt nhãn test.")
    write_text(root / "out/labels" / f"{name}.xml", data)
    result["status"] = "passed"
    result["accepted_sha256"] = hashlib.sha256(data.encode("utf-8")).hexdigest()
    write_text(qc_path, json_text(result))
    (root / "out/reviewed" / f"{name}.xml").unlink(missing_ok=True)
    print(f"QC đạt định dạng cho {count}/{len(names)} ảnh. Xem lại ảnh mẫu trước khi ghi quyết định.")
    return result


def accepted_labels(root, name, expected, qc):
    path = root / "out/labels" / f"{name}.xml"
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    images = parse_xml(data)
    if (qc["status"] != "passed" or digest != qc["accepted_sha256"]
            or len(images) != qc["reviewed_count"] or list(images) != expected[:len(images)]
            or validate(images, images)):
        raise LabError(f"Nhãn và kết quả QC của {name} không khớp. Chạy lại lab.py qc {name}.")
    return images


def read_qc(root, name, expected):
    result = read_json(root / "out/qc" / f"{name}.json")
    if isinstance(result, dict):
        status, count = result.get("status"), result.get("reviewed_count")
        flagged, samples = result.get("flagged"), result.get("recheck")
        digest = result.get("accepted_sha256")
        reviewed_digest = result.get("reviewed_sha256")
        if (result.get("batch") == name and result.get("expected_count") == len(expected)
                and type(count) is int and 1 <= count <= len(expected) and isinstance(flagged, dict)
                and all(key in expected[:count] and isinstance(reasons, list) and reasons
                        and all(isinstance(reason, str) for reason in reasons) for key, reasons in flagged.items())
                and isinstance(samples, list)
                and (samples == recheck_samples(expected[:count], flagged) or
                     (status == "failed" and not flagged and not samples))
                and "accepted_sha256" in result
                and ("reviewed_sha256" not in result or
                     (status == "failed" and flagged and isinstance(reviewed_digest, str)
                      and re.fullmatch(r"[0-9a-f]{64}", reviewed_digest)))
                and ((status == "passed" and not flagged and isinstance(digest, str)
                      and re.fullmatch(r"[0-9a-f]{64}", digest))
                     or (status == "failed" and digest is None))):
            return result
    raise LabError(f"Kết quả QC của {name} sai định dạng. Chạy lại lab.py qc {name}.")


def decision_counts(row, names, source, name, qc=None):
    try:
        selected, reviewed, flagged = (int(row[field]) for field in
                                      ("frames_selected", "frames_reviewed", "flagged_frames"))
    except ValueError:
        raise LabError(f"Điền số frame bằng số nguyên trong dòng {name} của BATCHES.csv.") from None
    if (not (selected == len(names) and 0 <= flagged <= reviewed <= selected)
            or (qc and (reviewed != qc["reviewed_count"] or flagged < flagged_reviewed(qc, names)))):
        raise LabError(f"Số frame trong dòng {name} của BATCHES.csv chưa đúng. Đối chiếu với lô và kết quả QC.")
    if row["model_source"] != source or (row["example_frame"] and row["example_frame"] not in names[:reviewed]):
        raise LabError(f"Nguồn model hoặc ID ví dụ của {name} sai. Đối chiếu với lô trong BATCHES.csv.")
    return reviewed


def pack_training(root, model=None):
    from split import load_split

    buckets = load_split(root)
    _, test_digest = frozen_test(root, buckets["test"])
    table = batches_table(root)
    rounds = ("seed", "r1", "r2")
    if model is None:
        model = next((key for key, name in (("M2", "r2"), ("M1", "r1"))
                      if name in table and table[name]["decision"]), "M0")
    required_batches = rounds[:MODELS.index(model) + 1]
    previous_rounds = required_batches[1:]
    if previous_rounds:
        next_round = {"M1": "r2", "M2": "r3"}[model]
        prior_picks(root, next_round, load_frames(root), buckets["pool"])
    labels = {}
    batch_counts = {}
    for name in required_batches:
        if table.get(name, {}).get("decision") != "Release":
            batch_counts[name] = 0
            continue
        names, _, source = batch_spec(root, buckets, name)
        qc = read_qc(root, name, names)
        decision_counts(table[name], names, source, name, qc)
        accepted = accepted_labels(root, name, names, qc)
        labels.update(accepted)
        batch_counts[name] = len(accepted)
    val = sorted(set(labels) & set(buckets["seed_val"]))
    train = sorted(set(labels) - set(val))
    if (not batch_counts["seed"] or not val or not set(train) & set(buckets["seed_train"])):
        raise LabError("Cần Release seed với ảnh đã duyệt ở cả seed_train và seed_val. Sửa seed và chạy QC.")
    if set(labels) & set(buckets["test"]):
        raise LabError("Split train chứa ảnh test. Khôi phục split rồi pack lại.")
    assigned = sorted(name for names in buckets.values() for name in names)
    output = root / "out" / f"pack_{model}.zip"

    def fill(archive):
        for name in assigned:
            archive.write(root / "data/images" / name, f"images/{name}")
        for name, image in sorted(labels.items()):
            archive.writestr(f"labels/{Path(name).stem}.txt", yolo_text(image))
        for role, names in buckets.items():
            archive.writestr(f"splits/{role}.txt", ids_text(sorted(names)))
        for name in previous_rounds:
            archive.write(round_path(root, name) / "picked.txt", f"out/rounds/{name}/picked.txt")
        for path in (*COLAB_SOURCES, "data/frames.csv"):
            archive.write(root / path, path)
        for role, names in (("train", train), ("val", val)):
            archive.writestr(f"{role}.txt", ids_text(f"./images/{name}" for name in names))
        archive.writestr("data.yaml", "train: train.txt\nval: val.txt\nnames:\n" +
                         "".join(f"  {index}: {label}\n" for index, label in enumerate(CLASSES)))
        archive.writestr("meta.json", json_text({"schema_version": 1, "model": model,
                                               "train_frames": len(train), "val_frames": len(val),
                                               "labels_by_batch": batch_counts,
                                               "test_sha256": test_digest}))

    with prediction_checkpoint(root, buckets["test"]) as (_, current_digest):
        if current_digest != test_digest:
            raise LabError("Bản test vừa thay đổi. Kiểm tra lại test đã chốt rồi tạo pack.")
        write_zip(output, fill)
    print(f"Đã tạo out/{output.name}: {len(train)} ảnh train, {len(val)} ảnh validation.")
    return output


def metric(numerator, denominator):
    return f"{numerator / denominator:.4f}" if denominator else "N/A"


def metrics(tp, fp, fn):
    return {"precision": metric(tp, tp + fp), "recall": metric(tp, tp + fn),
            "miss_rate": metric(fn, tp + fn)}


def evaluate_class(labels, predictions, category, errors=None):
    tp = fp = fn = 0
    false_positives, false_negatives = [], []
    for name, image in sorted(labels.items()):
        truth = [box for box in image.boxes if box.label == category]
        ranked = sorted((box for box in predictions.get(name, [])
                         if box.label == category and box.conf >= MIN_CONF),
                        key=lambda box: -box.conf)
        unmatched = dict(enumerate(truth))
        missed_predictions = 0
        for box in ranked:
            best = max(((iou(box, candidate), -index) for index, candidate in unmatched.items()),
                       default=(0.0, 0))
            if best[0] >= IOU_THRESHOLD:
                tp += 1
                del unmatched[-best[1]]
            else:
                missed_predictions += 1
                if errors is not None:
                    errors.append((name, "FP", box))
        if missed_predictions:
            false_positives.append(name)
        if unmatched:
            false_negatives.append(name)
            if errors is not None:
                errors.extend((name, "FN", box) for box in unmatched.values())
        fp += missed_predictions
        fn += len(unmatched)
    return {"tp": tp, "fp": fp, "fn": fn, **metrics(tp, fp, fn),
            "fp_examples": "|".join(false_positives[:3]), "fn_examples": "|".join(false_negatives[:3])}


def evaluation_rows(model, source, labels, digest, predictions, errors=None):
    rows = []
    for label in CLASSES:
        details = [] if errors is not None else None
        rows.append({"model": model, "model_source": source, "label": label,
                     "test_frames": len(labels), "test_sha256": digest,
                     **evaluate_class(labels, predictions, label, details)})
        if details:
            errors.extend(dict(zip(ERROR_FIELDS, (model, name, label, kind, *box.coords)))
                          for name, kind, box in details)
    return rows


def errors_html(labels, errors, images_dir, digest):
    by_frame = {}
    for row in errors:
        by_frame.setdefault(row["frame"], {}).setdefault(row["model"], []).append(row)
    sections = []
    for name, models in sorted(by_frame.items()):
        image = labels[name]
        encoded = base64.b64encode((images_dir / name).read_bytes()).decode("ascii")
        sections.append(f'<section id="{name}"><h2>{name}</h2>')
        for model, rows in sorted(models.items()):
            sections.append(f'<figure><figcaption>{model}</figcaption>'
                            f'<svg viewBox="0 0 {image.width} {image.height}" role="img" '
                            f'aria-label="{model} {name}">'
                            f'<image href="data:image/jpeg;base64,{encoded}" '
                            f'width="{image.width}" height="{image.height}"/>')
            boxes = [(box.label, "truth", box.coords) for box in image.boxes]
            boxes.extend((row["label"], row["error"], tuple(row[key] for key in ERROR_FIELDS[4:]))
                         for row in rows)
            for label, kind, (x1, y1, x2, y2) in boxes:
                caption = escape(label if kind == "truth" else f"{kind} {label}")
                sections.append(f'<g class="{kind}"><rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}"/>'
                                f'<text x="{x1+1}" y="{max(10, y1-2)}">{caption}</text></g>')
            sections.append("</svg></figure>")
        sections.append("</section>")
    return """<!doctype html><html lang="vi"><meta charset="utf-8"><title>FP và FN trên test đã chốt</title>
<style>
body{font:16px system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;background:#fafafa}
section{display:flex;flex-wrap:wrap;gap:12px;border-top:1px solid #ccc;margin-top:20px}
h2{flex-basis:100%;margin-bottom:0}figure{flex:1 1 310px;margin:0;max-width:550px}
svg{display:block;width:100%;font:9px sans-serif}rect{fill:none;stroke:currentColor;stroke-width:2}
svg text{fill:currentColor;stroke:#111;stroke-width:2;paint-order:stroke}
.truth{color:#8effb3}.FP{color:#ff8585}.FN{color:#8ddbff}
.FP rect{stroke-dasharray:6 3}.FN rect{stroke-dasharray:2 2}
.legend{background:#222;color:white;padding:10px;line-height:1.6}
</style><h1>FP và FN trên test đã chốt</h1>
<p class="legend"><span class="truth">Nét liền xanh lá: nhãn đã chốt.</span>
<span class="FP">Nét đứt đỏ: FP, box model dự đoán dư.</span>
<span class="FN">Nét chấm xanh dương: FN, box model bỏ sót.</span></p>
""" + f"<p>SHA-256 <code>{digest}</code></p>" + ("".join(sections) or "<p>Không có FP hoặc FN.</p>")


def evaluate_models(root, inputs, *, images_dir=None):
    from split import load_split

    buckets = load_split(root)
    expected = buckets["test"]
    if any(not path.is_file() for path in inputs.values()):
        raise LabError("Thiếu ZIP dự đoán. Chạy từ thư mục chứa scripts và data. Kiểm tra đường dẫn ZIP.")
    rows, errors = [], []
    with prediction_checkpoint(root, expected) as (labels, digest):
        for model, path in inputs.items():
            meta, predictions, _ = load_model(path, model, expected, test_digest=digest)
            rows.extend(evaluation_rows(model, meta["model_source"], labels, digest, predictions, errors))
        html = errors_html(labels, errors, images_dir or root / "data/images", digest)
    write_text(root / "out/evaluation.csv", csv_text(EVAL_FIELDS, rows))
    write_text(root / "out/errors.csv", csv_text(ERROR_FIELDS, errors))
    write_text(root / "out/errors.html", html)
    print(f"Đã đo trên {len(labels)} ảnh test đã chốt tại confidence 0,25 và IoU 0,50.")
    for row in rows:
        print(f"{row['model']} ({row['model_source']}) {row['label']} | "
              f"TP {row['tp']} · FP {row['fp']} · FN {row['fn']} | "
              f"precision {row['precision']} · recall {row['recall']} · miss rate {row['miss_rate']}")
        if row["fp_examples"] or row["fn_examples"]:
            print(f"  Ví dụ FP {row['fp_examples'] or '—'} · FN {row['fn_examples'] or '—'}")
    print("Kết quả ở out/evaluation.csv. Xem từng box lỗi trong out/errors.csv và out/errors.html.")
    return rows


def evaluation_evidence(path, labels, digest):
    rows = read_csv(path, EVAL_FIELDS)
    return rows, evaluation_sources(rows, labels, digest)


def evaluation_sources(rows, labels, digest):
    seen = set()
    sources = {}
    totals = {category: sum(box.label == category for image in labels.values() for box in image.boxes)
              for category in CLASSES}
    for row in rows:
        model, category, source = row["model"], row["label"], row["model_source"]
        pair = model, category
        try:
            tp, fp, fn = (int(row[field]) for field in ("tp", "fp", "fn"))
            values_valid = min(tp, fp, fn) >= 0 and tp + fn == totals.get(category)
            values_valid &= all(row[key] == value for key, value in metrics(tp, fp, fn).items())
        except (ValueError, OverflowError):
            values_valid = False
        if (model not in MODELS or category not in CLASSES or source not in SOURCES
                or sources.setdefault(model, source) != source or pair in seen
                or row["test_frames"] != str(len(labels)) or row["test_sha256"] != digest
                or not values_valid):
            raise LabError("evaluation.csv sai định dạng hoặc không khớp test đã chốt. Chạy lại evaluate.")
        for count, field in ((fp, "fp_examples"), (fn, "fn_examples")):
            examples = row[field].split("|") if row[field] else []
            if (len(examples) != len(set(examples)) or not set(examples) <= labels.keys()
                    or (count > 0 and not examples) or len(examples) > min(3, count)):
                raise LabError("ID ảnh lỗi trong evaluation.csv chưa đúng. Chạy lại evaluate.")
        seen.add(pair)
    if not sources or any((model, label) not in seen for model in sources for label in CLASSES):
        raise LabError("evaluation.csv cần đủ ba lớp cho từng model. Chạy lại evaluate.")
    return sources


def report_missing(report):
    report = re.sub(r"<!--.*?-->", "", report, flags=re.S)
    answers = {}
    heading = ""
    for line in report.splitlines():
        match = re.match(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$", line)
        if match:
            heading = match[1].strip().casefold()
        elif re.search(r"\w", line) and "…" not in line and "..." not in line:
            answers[heading] = True
    return [prompt for prompt in REPORT_PROMPTS if not answers.get(prompt.casefold())]


def submission_evidence(root):
    from split import load_split, split_summary

    files, missing = {}, []
    out = root / "out"
    table = batches_table(root)
    report = read_utf8(root / "submission/REPORT.md")
    missing.extend(f"điền mục \"{section}\" trong submission/REPORT.md" for section in report_missing(report))
    text = report + "\n" + "\n".join(row["reason"] for row in table.values())
    if IDENTIFIER.search(text):
        raise LabError("Bài nộp có dấu hiệu chứa thông tin cá nhân hoặc đường dẫn máy. Xóa thông tin rồi kiểm lại.")
    files["submission/REPORT.md"] = report
    files["submission/BATCHES.csv"] = csv_text(BATCH_FIELDS, (
        table[name] for name in BATCHES if name in table
    ))
    split_dir = out / "split"
    if not split_dir.exists():
        missing.append("chạy split.py để tạo bốn danh sách và summary.json")
        downstream = ("frozen", "rounds", "evaluation.csv", "qc", "labels", "reviewed")
        if any((out / name).exists() for name in downstream):
            raise LabError("Có kết quả sau split nhưng thiếu danh sách split. Chạy lại split.py.")
        return files, missing

    buckets = load_split(root)
    summary = split_summary(load_frames(root), buckets)
    if read_json(split_dir / "summary.json") != summary:
        raise LabError("summary.json không khớp các danh sách split. Chạy lại split.py.")
    for role in SPLITS:
        files[f"split/{role}.txt"] = ids_text(sorted(buckets[role]))
    files["split/summary.json"] = json_text(summary)

    labels, digest = None, None
    if any((out / "frozen" / name).exists()
           for name in ("test.xml", "test.sha256", "predictions_opened.sha256")):
        labels, digest = frozen_test(root, buckets["test"])
        files["frozen/test.xml"] = xml_text(labels)
        files["frozen/test.sha256"] = digest + "\n"
        if hashlib.sha256(files["frozen/test.xml"].encode("utf-8")).hexdigest() != digest:
            raise LabError("Bản test đã chốt cần đúng XML do QC tạo. Khôi phục tệp gốc của QC.")
    else:
        missing.append("chốt nhãn test bằng lab.py qc test")

    for name in BATCHES:
        required = name != "r3"
        round_batch = name in ROUND_MODELS
        row = table.get(name, {})
        decision = row.get("decision", "")
        has_picks = round_batch and (round_path(root, name) / "picked.txt").exists()
        has_qc = (out / "qc" / f"{name}.json").exists()
        has_labels = (out / "labels" / f"{name}.xml").exists()
        if round_batch and not has_picks:
            if has_qc or has_labels or decision:
                raise LabError(f"Lô {name} thiếu picked.txt. Khôi phục danh sách từ pick.py.")
            if required:
                missing.append(f"chọn ảnh {name} bằng pick.py")
            continue
        names, draft, source = batch_spec(root, buckets, name)
        if has_picks:
            picked = read_ids(round_path(root, name) / "picked.txt")
            files[f"rounds/{name}/picked.txt"] = ids_text(picked)
            if has_qc and source == "own" and draft.is_file():
                images = read_xml(draft)
                if not validate(images, names, near_duplicates=False):
                    files[f"drafts/{name}.xml"] = xml_text(images, source="auto")
        if not required and not decision:
            continue
        if not decision:
            missing.append(f"ghi quyết định {name} trong BATCHES.csv")
        elif not row["reason"]:
            missing.append(f"ghi lý do quyết định {name} trong BATCHES.csv")
        if decision and row["frames_reviewed"] not in ("", "0") and not row["example_frame"]:
            missing.append(f"ghi ID ví dụ QC của {name} trong BATCHES.csv")
        if not has_qc:
            if decision:
                decision_counts(row, names, source, name)
            if has_labels or (decision == "Release"):
                raise LabError(f"Lô {name} thiếu kết quả QC. Chạy lab.py qc {name}.")
            missing.append(f"chạy QC cho {name}")
            continue
        qc = read_qc(root, name, names)
        if decision:
            decision_counts(row, names, source, name, qc)
        saved_qc = {
            key: qc[key] for key in ("batch", "status", "expected_count", "reviewed_count",
                                     "flagged", "recheck", "accepted_sha256")
        }
        if "reviewed_sha256" in qc:
            images = failed_review_labels(out, name, names, qc)
            saved_qc["reviewed_sha256"] = qc["reviewed_sha256"]
            files[f"reviewed/{name}.xml"] = xml_text(images)
        files[f"qc/{name}.json"] = json_text(saved_qc)
        if qc["status"] == "passed":
            accepted = accepted_labels(root, name, names, qc)
            if name == "test":
                if digest != qc["accepted_sha256"]:
                    raise LabError("Bản test đã chốt không khớp QC. Khôi phục tệp test đã chốt.")
            else:
                files[f"labels/{name}.xml"] = xml_text(accepted)
        elif decision == "Release":
            raise LabError(f"Lô {name} chưa qua QC. Sửa nhãn hoặc cập nhật quyết định trong BATCHES.csv.")
        elif not decision:
            missing.append(f"xử lý kết quả QC của {name}")

    path = out / "evaluation.csv"
    if path.exists():
        if labels is None:
            raise LabError("Kết quả đánh giá thiếu bản test đã chốt. Khôi phục test và chạy lại evaluate.")
        rows, evaluated = evaluation_evidence(path, labels, digest)
        files["evaluation.csv"] = csv_text(EVAL_FIELDS, rows)
        if set(evaluated) != set(MODELS):
            missing.append("đánh giá đủ M0, M1 và M2")
    else:
        missing.append("chạy lab.py evaluate")
    return files, missing


def failed_review_labels(out, name, names, qc):
    data = (out / "reviewed" / f"{name}.xml").read_bytes()
    images = parse_xml(data)
    if (hashlib.sha256(data).hexdigest() != qc["reviewed_sha256"]
            or list(images) != names[:qc["reviewed_count"]] or validate(images, images) != qc["flagged"]):
        raise LabError(f"XML phần đã duyệt của {name} không khớp QC. Chạy lại lab.py qc {name}.")
    return images


def check_submission(root, partial=False, make_zip=False):
    files, missing = submission_evidence(root)
    if missing:
        for item in missing:
            print(f"Còn thiếu: {item}.")
        if not partial:
            raise LabError("Bài nộp chưa đủ. Hoàn thành các mục trên hoặc dùng --partial nếu hết thời gian.")
    if make_zip:
        def fill(archive):
            for name, content in sorted(files.items()):
                archive.writestr(name, content)

        write_zip(root / "out/submission_day19.zip", fill)
        print("Đã tạo out/submission_day19.zip.")
    print(f"Đạt kiểm tra định dạng cho {len(files)} tệp bằng chứng.")
    return files


def main():
    parser = Parser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True, title="Lệnh")
    batch = commands.add_parser("batch", help="Tạo lô gán nhãn và editor offline.")
    batch.add_argument("name", choices=BATCHES)
    qc = commands.add_parser("qc", help="Kiểm tra XML hoặc ZIP CVAT. Chốt test nếu QC đạt.")
    qc.add_argument("name", choices=BATCHES)
    qc.add_argument("input", type=Path, metavar="XML_HOẶC_ZIP")
    qc.add_argument("--reviewed", type=int, help="Giữ N ảnh đã duyệt đầu tiên theo thứ tự ID.")
    qc.add_argument("--fill-batches", action="store_true", help="Cập nhật số liệu và nguồn trong BATCHES.csv.")
    qc.add_argument("--allow-shrink", action="store_true", help="Cho phép chốt ít ảnh test hơn trước khi khóa test.")
    pack = commands.add_parser("pack", help="Tạo ZIP ảnh và nhãn Release cho Colab.")
    pack.add_argument("--model", choices=MODELS, help="Chọn mốc train. Mặc định theo quyết định đã ghi.")
    evaluate = commands.add_parser("evaluate", help="Đo dự đoán trên bản test đã chốt.")
    evaluate.add_argument("zip", nargs="?", type=Path, default=REFERENCE, metavar="ZIP",
                          help="ZIP mặc định cho các model. Mặc định dùng data/reference.zip.")
    evaluate.add_argument("--model", action="append", choices=MODELS,
                          help="Chọn một model để đo. Lặp tham số để chọn nhiều model.")
    for model in MODELS:
        evaluate.add_argument(f"--{model.lower()}", type=Path, metavar="ZIP", help=f"Chỉ định ZIP cho {model}.")
    for name, description in (("check", "Kiểm tra tệp và định dạng bài nộp."),
                              ("zip", "Tạo ZIP bài nộp từ bằng chứng đã kiểm.")):
        submission = commands.add_parser(name, help=description)
        submission.add_argument("--partial", action="store_true", help="Kiểm phần đã hoàn thành khi hết thời gian.")
    args = parser.parse_args()
    check_workdir()
    check_split_code()
    match args.command:
        case "batch":
            make_batch(ROOT, args.name)
        case "qc":
            quality_control(ROOT, args.name, args.input, args.reviewed, args.fill_batches, args.allow_shrink)
        case "pack":
            pack_training(ROOT, args.model)
        case "evaluate":
            requested = args.model or MODELS
            evaluate_models(ROOT, {model: getattr(args, model.lower()) or args.zip
                                   for model in MODELS if model in requested})
        case "check" | "zip":
            check_submission(ROOT, args.partial, make_zip=args.command == "zip")


if __name__ == "__main__":
    raise SystemExit(run_cli(main))
