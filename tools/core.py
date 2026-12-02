"""Phần dùng chung. Chỉ dùng thư viện chuẩn để chạy được trên laptop."""
import csv
import hashlib
import math
import xml.etree.ElementTree as ET
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ("car", "truck", "pedestrian")
WIDTH, HEIGHT = 480, 300
MIN_HEIGHT = 16
MIN_CONF = 0.25
MIN_GAP = 3.0
ROUNDS = ("round0", "round1", "round2", "round3")
BUDGET = {"round0": 20, "round1": 15, "round2": 15, "round3": 15}
TEST_SIZE = 30

Box = namedtuple("Box", "label x1 y1 x2 y2 conf", defaults=(None,))


class LabError(Exception):
    pass


def load_frames(root=ROOT):
    source = "data/frames.csv"
    required = ("frame", "recording", "t_s", "split")
    frames = {}
    with open(root / source, encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        try:
            header = next(rows, [])
            missing = [column for column in required if column not in header]
            if missing:
                raise LabError(f"{source} · dòng 1: thiếu cột {', '.join(missing)}.")
            if len(header) != len(set(header)):
                raise LabError(f"{source} · dòng 1: có tên cột trùng.")
            columns = [header.index(column) for column in required]
            for row in rows:
                if not row:
                    continue
                location = f"{source} · dòng {rows.line_num}"
                if len(row) != len(header):
                    raise LabError(f"{location}: số ô không khớp số cột.")
                name, recording, time, split = (row[index] for index in columns)
                if not name or name in (".", "..") or any(char in name for char in "/\\:\r\n"):
                    raise LabError(f"{location}: cột frame phải là tên tệp ảnh.")
                if name in frames:
                    raise LabError(f"{location}: cột frame trùng tên {name}.")
                if not recording.strip():
                    raise LabError(f"{location}: cột recording đang trống.")
                if split not in ("test", "pool"):
                    raise LabError(f"{location}: cột split phải là test hoặc pool.")
                try:
                    seconds = float(time)
                except ValueError:
                    seconds = math.nan
                if "_" in time or not math.isfinite(seconds) or seconds < 0:
                    raise LabError(f"{location}: cột t_s phải là số hữu hạn không âm.")
                frames[name] = (recording, seconds, split)
        except (csv.Error, UnicodeError):
            line = max(1, rows.line_num)
            raise LabError(f"{source} · dòng {line}: CSV hoặc mã hóa UTF-8 không hợp lệ.") from None
    if not frames:
        raise LabError(f"{source} · dòng 2: chưa có dữ liệu ảnh.")
    return frames


def split_names(split, root=ROOT):
    return sorted(name for name, (_, _, value) in load_frames(root).items() if value == split)


def image_path(name, root=ROOT):
    split = load_frames(root)[name][2]
    return root / "data" / split / "images" / name


def read_ids(path):
    return [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def too_close(frames, name, others, gap=MIN_GAP):
    recording, time, _ = frames[name]
    return any(frames[o][0] == recording and abs(frames[o][1] - time) < gap for o in others)


def read_xml(path, *, raw=None):
    """CVAT for images 1.1 -> {tên ảnh: (đã duyệt, [Box])}."""
    try:
        source = Path(path).read_bytes() if raw is None else raw
        root = ET.fromstring(source.decode("utf-8-sig"))
        if root.tag != "annotations" or root.findtext("version") != "1.1":
            raise ValueError("Sai định dạng CVAT for images 1.1.")
        result = {}
        for image in root.findall("image"):
            name = image.get("name")
            if not name or name in result or (image.get("width"), image.get("height")) != (str(WIDTH), str(HEIGHT)):
                raise ValueError("Tên hoặc kích thước ảnh không hợp lệ.")
            if image.get("reviewed") not in (None, "0", "1"):
                raise ValueError("Sai trạng thái duyệt.")
            boxes = [Box(b.get("label"), *(float(b.get(k)) for k in ("xtl", "ytl", "xbr", "ybr")))
                     for b in image.findall("box")]
            result[name] = (image.get("reviewed") != "0", boxes)
        return result
    except (ET.ParseError, TypeError, ValueError, UnicodeError):
        raise LabError(f"{Path(path).name} không phải XML hợp lệ. Tải lại từ editor.") from None


def xml_text(labels):
    """{tên ảnh: [Box]} -> XML ổn định, dùng để lưu vào repo."""
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    for index, name in enumerate(sorted(labels)):
        image = ET.SubElement(root, "image", id=str(index), name=name,
                              width=str(WIDTH), height=str(HEIGHT))
        for box in labels[name]:
            ET.SubElement(image, "box", label=box.label, xtl=f"{box.x1:.2f}", ytl=f"{box.y1:.2f}",
                          xbr=f"{box.x2:.2f}", ybr=f"{box.y2:.2f}", occluded="0", z_order="0")
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"


def load_labels(path, *, raw=None):
    return {name: boxes for name, (_, boxes) in read_xml(path, raw=raw).items()}


def box_errors(boxes):
    errors = []
    for i, box in enumerate(boxes, 1):
        if box.label not in CLASSES:
            errors.append(f"box {i}: lớp '{box.label}' không hợp lệ")
        if not (0 <= box.x1 < box.x2 <= WIDTH and 0 <= box.y1 < box.y2 <= HEIGHT):
            errors.append(f"box {i}: rỗng hoặc ngoài ảnh")
        elif box.y2 - box.y1 < MIN_HEIGHT - 1e-6:
            errors.append(f"box {i}: thấp hơn {MIN_HEIGHT} px")
        if any(iou(box, other) > 0.90 for other in boxes[:i - 1]):
            errors.append(f"box {i}: gần trùng box khác (IoU > 0,90)")
    return errors


def iou(a, b):
    w = min(a.x2, b.x2) - max(a.x1, b.x1)
    h = min(a.y2, b.y2) - max(a.y1, b.y1)
    if w <= 0 or h <= 0:
        return 0.0
    inter = w * h
    return inter / ((a.x2 - a.x1) * (a.y2 - a.y1) + (b.x2 - b.x1) * (b.y2 - b.y1) - inter)


def yolo_text(boxes):
    return "".join(
        f"{CLASSES.index(b.label)} {(b.x1 + b.x2) / 2 / WIDTH:.8f} {(b.y1 + b.y2) / 2 / HEIGHT:.8f} "
        f"{(b.x2 - b.x1) / WIDTH:.8f} {(b.y2 - b.y1) / HEIGHT:.8f}\n" for b in boxes)


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frozen_test(root=ROOT):
    """Trả về (nhãn test, mã băm). Báo lỗi nếu test chưa chốt hoặc đã bị sửa."""
    labels, seal = root / "labels/test.xml", root / "labels/test.sha256"
    if not labels.is_file() or not seal.is_file():
        raise LabError("Chưa chốt test. Gán nhãn test rồi chạy: al.py import test <tệp XML>.")
    digest = file_sha256(labels)
    if digest != seal.read_text(encoding="utf-8").strip():
        raise LabError("labels/test.xml đã bị sửa sau khi chốt. Khôi phục bản đã commit.")
    truth = load_labels(labels)
    if set(truth) != set(split_names("test", root)):
        raise LabError("labels/test.xml phải chứa đúng danh sách 30 ảnh test.")
    if not any(truth.values()):
        raise LabError("Bộ test cần ít nhất một box hợp lệ trong 30 ảnh.")
    for name, boxes in truth.items():
        errors = box_errors(boxes)
        if errors:
            raise LabError(f"labels/test.xml · {name}: {errors[0]}")
    return truth, digest


def average_precision(hits, total):
    """hits: danh sách đúng/sai theo confidence giảm dần."""
    tp = 0
    points = []
    for index, hit in enumerate(hits, 1):
        tp += hit
        points.append((tp / total, tp / index))
    area, previous_recall, best = 0.0, 0.0, 0.0
    envelope = []
    for recall, precision in reversed(points):
        best = max(best, precision)
        envelope.append((recall, best))
    for recall, precision in reversed(envelope):
        area += (recall - previous_recall) * precision
        previous_recall = recall
    return area


def evaluate(predictions, truth, threshold=0.5):
    """predictions và truth: {tên ảnh: [Box]}. AP50 theo lớp, P/R/F1 ở conf 0.25."""
    result = {"classes": {}}
    for label in CLASSES:
        total = sum(box.label == label for boxes in truth.values() for box in boxes)
        found = sorted(((box.conf, name, box) for name in truth for box in predictions.get(name, [])
                        if box.label == label), key=lambda item: (-item[0], item[1], item[2].x1))
        used = {name: set() for name in truth}
        hits = []
        for _, name, box in found:
            candidates = [(iou(box, gt), i) for i, gt in enumerate(truth[name])
                          if gt.label == label and i not in used[name]]
            score, index = max(candidates, default=(0.0, -1))
            hits.append(score >= threshold)
            if score >= threshold:
                used[name].add(index)
        kept = [hit for hit, (conf, _, _) in zip(hits, found) if conf >= MIN_CONF]
        tp, fp = sum(kept), len(kept) - sum(kept)
        precision = tp / (tp + fp) if kept else None
        recall = tp / total if total else None
        result["classes"][label] = {
            "gt": total, "tp": tp, "fp": fp, "fn": total - tp,
            "ap50": average_precision(hits, total) if total else None,
            "precision": precision, "recall": recall,
            "f1": 2 * tp / (2 * tp + fp + total - tp) if total + fp else None,
        }
    aps = [c["ap50"] for c in result["classes"].values() if c["ap50"] is not None]
    tp = sum(c["tp"] for c in result["classes"].values())
    fp = sum(c["fp"] for c in result["classes"].values())
    gt = sum(c["gt"] for c in result["classes"].values())
    result.update(map50=sum(aps) / len(aps) if aps else None,
                  precision=tp / (tp + fp) if tp + fp else None,
                  recall=tp / gt if gt else None,
                  f1=2 * tp / (gt + tp + fp) if gt + fp else None)
    return result


def uncertainty(confidences, top=3):
    """Điểm bất định của một ảnh, từ 0 đến 1.

    Mỗi box: 1 - |2c - 1|, cao nhất khi confidence = 0,5. Điểm ảnh là trung bình
    `top` box bất định nhất (thiếu box tính 0). Ảnh không có box nào nhận 0,5 vì
    model có thể đang bỏ sót hoàn toàn.
    """
    if not confidences:
        return 0.5
    values = sorted((1 - abs(2 * c - 1) for c in confidences), reverse=True)[:top]
    return sum(values) / top


def select_uncertain(frames, confidences, labeled, n, similar=lambda a, b: False, max_empty=2):
    """Chọn n ảnh điểm cao nhất, cách nhau >= 3 giây và không gần như trùng hình."""
    order = sorted(confidences, key=lambda name: (-uncertainty(confidences[name]), name))
    picked, empty = [], 0
    for name in order:
        if len(picked) == n:
            break
        taken = list(labeled) + picked
        if name in taken or too_close(frames, name, taken):
            continue
        if not confidences[name] and empty >= max_empty:
            continue
        if any(similar(name, other) for other in taken):
            continue
        picked.append(name)
        empty += not confidences[name]
    return picked
