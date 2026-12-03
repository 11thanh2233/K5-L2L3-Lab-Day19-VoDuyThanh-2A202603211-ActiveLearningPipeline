"""Hợp đồng các tệp kết quả dùng chung giữa laptop và notebook."""
import csv
import json
import zipfile
from pathlib import PurePosixPath

from core import CLASSES, HEIGHT, ROUNDS, WIDTH, LabError, file_sha256

EVALUATION_FILES = ("metrics.json", "test_predictions.csv", "preview.jpg")
PREDICTION_HEADER = ("frame", "label", "conf", "x1", "y1", "x2", "y2")
SCORE_HEADER = ("frame", "uncertainty", "boxes_conf_005", "selected_for")


def read_metrics(path, test_images, digest=None):
    name = f"results/{path.parent.name}/metrics.json"
    try:
        metrics = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise LabError(f"{name}: thiếu tệp hoặc JSON không hợp lệ.") from None
    if not isinstance(metrics, dict):
        raise LabError(f"{name}: cần một đối tượng JSON.")
    stored_digest = metrics.get("test_sha256")
    if not isinstance(stored_digest, str) or len(stored_digest) != 64 or not all(
        c in "0123456789abcdef" for c in stored_digest
    ):
        raise LabError(f"{name}: test_sha256 không hợp lệ.")
    if digest is not None and stored_digest != digest:
        raise LabError(f"{name}: được đo trên bản test khác.")
    if type(metrics.get("test_images")) is not int or metrics["test_images"] != test_images:
        raise LabError(f"{name}: số ảnh test phải là {test_images}.")
    if type(metrics.get("train_images")) is not int or metrics["train_images"] < 0:
        raise LabError(f"{name}: train_images phải là số nguyên không âm.")
    for key in ("map50", "precision", "recall", "f1"):
        check_probability(metrics, key, name)
    classes = metrics.get("classes")
    if not isinstance(classes, dict) or set(classes) != set(CLASSES):
        raise LabError(f"{name}: thiếu các chỉ số theo lớp.")
    for label, stats in classes.items():
        if not isinstance(stats, dict):
            raise LabError(f"{name}: chỉ số của {label} không hợp lệ.")
        for key in ("gt", "tp", "fp", "fn"):
            if type(stats.get(key)) is not int or stats[key] < 0:
                raise LabError(f"{name}: {label}.{key} phải là số nguyên không âm.")
        if stats["tp"] + stats["fn"] != stats["gt"]:
            raise LabError(f"{name}: tp + fn phải bằng gt ở lớp {label}.")
        for key in ("ap50", "precision", "recall", "f1"):
            check_probability(stats, key, f"{name} ({label})")
    return metrics


def check_training_labels(path, metrics, labels_dir):
    phase = path.parent.name
    if phase == "baseline":
        return

    name = f"results/{phase}/metrics.json"
    expected = ROUNDS[:ROUNDS.index(phase) + 1]
    hashes = metrics.get("train_labels_sha256")
    if "train_labels_sha256" not in metrics:
        raise LabError(f"{name}: thiếu mã băm nhãn train. Cập nhật mã từ repo gốc rồi chạy lại {phase}.")
    if not isinstance(hashes, dict) or set(hashes) != set(expected):
        raise LabError(f"{name}: mã băm nhãn train không đủ các vòng đến {phase}.")

    for round_name in expected:
        saved = hashes[round_name]
        if (not isinstance(saved, str) or len(saved) != 64
                or any(c not in "0123456789abcdef" for c in saved)):
            raise LabError(f"{name}: mã băm nhãn train của {round_name} không hợp lệ.")
        labels = labels_dir / f"{round_name}.xml"
        if not labels.is_file():
            raise LabError(f"{name}: thiếu labels/{round_name}.xml. Nhập nhãn trước khi nhận kết quả.")
        if file_sha256(labels) != saved:
            raise LabError(
                f"{name}: labels/{round_name}.xml đã thay đổi. Chạy lại từ {round_name}."
            )


def check_probability(values, key, name):
    if key in values:
        value = values[key]
        if value is None or (type(value) in (int, float) and 0 <= value <= 1):
            return
    raise LabError(f"{name}: {key} phải nằm trong [0, 1] hoặc null nếu chưa xác định.")


def csv_rows(path, header):
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream, strict=True)
            if tuple(next(rows, ())) != header:
                raise LabError(f"{path.parent.name}/{path.name}: sai tên hoặc thứ tự cột.")
            for index, row in enumerate(rows, 2):
                if not row:
                    continue
                if len(row) != len(header):
                    raise LabError(f"{path.parent.name}/{path.name}: dòng {index} sai số cột.")
                yield index, row
    except (OSError, UnicodeError, csv.Error):
        raise LabError(f"{path.parent.name}/{path.name}: thiếu tệp hoặc không đọc được CSV.") from None


def check_predictions(path, test_names):
    for index, (frame, label, conf, x1, y1, x2, y2) in csv_rows(path, PREDICTION_HEADER):
        try:
            conf, x1, y1, x2, y2 = map(float, (conf, x1, y1, x2, y2))
        except ValueError:
            raise LabError(f"{path.parent.name}/{path.name}: dòng {index} có giá trị không phải số.") from None
        if frame not in test_names or label not in CLASSES:
            raise LabError(f"{path.parent.name}/{path.name}: dòng {index} có ID ảnh hoặc lớp sai.")
        if not (0 <= conf <= 1 and 0 <= x1 < x2 <= WIDTH and 0 <= y1 < y2 <= HEIGHT):
            raise LabError(f"{path.parent.name}/{path.name}: dòng {index} có confidence hoặc tọa độ sai.")


def read_scores(path, pool, next_round):
    seen, selected = set(), set()
    for index, (frame, score, count, target) in csv_rows(path, SCORE_HEADER):
        try:
            score, count = float(score), int(count)
        except ValueError:
            raise LabError(f"{path.parent.name}/{path.name}: dòng {index} có giá trị không phải số.") from None
        if frame not in pool or frame in seen or not 0 <= score <= 1 or count < 0:
            raise LabError(f"{path.parent.name}/{path.name}: dòng {index} có ID trùng/sai, điểm hoặc số box không hợp lệ.")
        if target not in ("", next_round):
            raise LabError(f"{path.parent.name}/{path.name}: dòng {index} ghi sai vòng được chọn.")
        seen.add(frame)
        if target:
            selected.add(frame)
    return seen, selected


def check_model(path):
    # Kiểm cấu trúc checkpoint mà không giải tuần tự hóa dữ liệu của model.
    try:
        with zipfile.ZipFile(path) as archive:
            if any(PurePosixPath(n).name == "data.pkl" for n in archive.namelist()) and not archive.testzip():
                return
    except (OSError, RuntimeError, zipfile.BadZipFile):
        pass
    raise LabError(f"{path.parent.name}/{path.name}: thiếu hoặc không phải checkpoint PyTorch hợp lệ.")


def check_preview(path):
    try:
        with path.open("rb") as stream:
            if stream.read(2) == b"\xff\xd8":
                stream.seek(-2, 2)
                if stream.read(2) == b"\xff\xd9":
                    return
    except OSError:
        pass
    raise LabError(f"{path.parent.name}/{path.name}: thiếu hoặc không phải ảnh JPEG hợp lệ.")
