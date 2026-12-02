"""Chạy trên Colab (GPU): đo baseline, train một vòng, đo trên test, chọn ảnh cho vòng sau."""
import argparse
import csv
import gc
import hashlib
import json
import shutil
import zipfile
from copy import deepcopy
from pathlib import Path

import torch
import ultralytics
from PIL import Image, ImageChops, ImageDraw, ImageStat
from ultralytics import YOLO
from ultralytics.models.yolo.detect import DetectionTrainer

from core import (BUDGET, CLASSES, HEIGHT, MIN_CONF, MIN_HEIGHT, ROOT, ROUNDS, WIDTH, Box, LabError, evaluate, file_sha256,
                  frozen_test, image_path, load_frames, load_labels, read_ids, select_uncertain,
                  split_names, uncertainty, write_text, xml_text, yolo_text)
from results import EVALUATION_FILES

# Giữ nguyên cấu hình giữa các vòng để chênh lệch đến từ dữ liệu.
# freeze=23: chỉ train đầu phát hiện. Vài chục ảnh chưa đủ để train sâu hơn.
CONFIG = {
    "epochs": 50, "imgsz": 640, "batch": 8, "freeze": 23, "optimizer": "AdamW", "lr0": 0.001,
    "lrf": 0.1, "warmup_epochs": 2, "nbs": 8, "mosaic": 0.5, "close_mosaic": 10, "scale": 0.3,
    "fliplr": 0.5, "seed": 19, "deterministic": True, "workers": 2, "val": False, "plots": False,
}
COCO_NAMES = ("car", "truck", "person")  # theo thứ tự CLASSES
EVAL_CONF = 0.001  # lấy cả box yếu để tính AP
SCORE_CONF = 0.05
SIMILAR_LIMIT = 6.0  # chênh lệch xám trung bình (0-255) của ảnh thu nhỏ


class TransferTrainer(DetectionTrainer):
    """Giữ lại hàng car, truck, person của đầu phân loại COCO khi chuyển sang 3 lớp."""

    def get_model(self, cfg=None, weights=None, verbose=True):
        model = super().get_model(cfg, weights, verbose)
        source, target = weights.model[-1], model.model[-1]
        channels = [next(i for i, n in weights.names.items() if n == name) for name in COCO_NAMES]
        for attribute in ("cv3", "one2one_cv3"):
            branches = deepcopy(getattr(source, attribute)).float()
            for branch in branches:
                old = branch[-1]
                new = torch.nn.Conv2d(old.in_channels, len(channels), 1)
                with torch.no_grad():
                    new.weight.copy_(old.weight[channels])
                    new.bias.copy_(old.bias[channels])
                branch[-1] = new
            setattr(target, attribute, branches)
        return model


def device():
    if torch.cuda.is_available():
        return 0
    return "mps" if torch.backends.mps.is_available() else "cpu"


def predict(model, names, conf, imgsz, class_map):
    """class_map: chỉ số lớp của model -> tên lớp của lab."""
    result = {}
    for start in range(0, len(names), 16):
        chunk = names[start:start + 16]
        outputs = model.predict([str(image_path(n)) for n in chunk], conf=conf, imgsz=imgsz,
                                classes=sorted(class_map), device=device(), verbose=False)
        for name, output in zip(chunk, outputs):
            boxes = []
            for x1, y1, x2, y2, score, category in output.boxes.data.cpu().tolist():
                x1, x2 = max(0.0, x1), min(float(WIDTH), x2)
                y1, y2 = max(0.0, y1), min(float(HEIGHT), y2)
                if x2 > x1 and y2 - y1 >= MIN_HEIGHT:
                    boxes.append(Box(class_map[int(category)], x1, y1, x2, y2, score))
            result[name] = boxes
    return result


def preview(predictions, truth, path, count=6):
    """Ghép vài ảnh test: nhãn của bạn màu xanh lá, dự đoán (conf >= 0,25) màu đỏ."""
    names = sorted(truth)[::max(1, len(truth) // count)][:count]
    sheet = Image.new("RGB", (WIDTH * 4, HEIGHT * 2 * ((len(names) + 1) // 2)))
    for index, name in enumerate(names):
        image = Image.open(image_path(name)).convert("RGB").resize((WIDTH * 2, HEIGHT * 2))
        draw = ImageDraw.Draw(image)
        for box in truth[name]:
            draw.rectangle([v * 2 for v in box[1:5]], outline=(0, 255, 0), width=2)
        for box in predictions[name]:
            if box.conf >= MIN_CONF:
                draw.rectangle([v * 2 for v in box[1:5]], outline=(255, 40, 40), width=2)
                draw.text((box.x1 * 2 + 2, box.y1 * 2 + 2), f"{box.label} {box.conf:.2f}", fill=(255, 40, 40))
        draw.text((6, 6), name, fill=(255, 255, 0))
        sheet.paste(image, ((index % 2) * WIDTH * 2, (index // 2) * HEIGHT * 2))
    sheet.save(path, quality=85)


def save_evaluation(directory, predictions, truth, digest, extra):
    directory.mkdir(parents=True, exist_ok=True)
    metrics = evaluate(predictions, truth)
    metrics.update(test_sha256=digest, test_images=len(truth), **extra,
                   versions={"ultralytics": ultralytics.__version__, "torch": str(torch.__version__)})
    write_text(directory / "metrics.json", json.dumps(metrics, indent=2) + "\n")
    rows = ["frame,label,conf,x1,y1,x2,y2"]
    rows += [f"{n},{b.label},{b.conf:.4f},{b.x1:.1f},{b.y1:.1f},{b.x2:.1f},{b.y2:.1f}"
             for n in sorted(predictions) for b in predictions[n] if b.conf >= MIN_CONF]
    write_text(directory / "test_predictions.csv", "\n".join(rows) + "\n")
    preview(predictions, truth, directory / "preview.jpg")
    summary = []
    for key in ("map50", "precision", "recall"):
        value = metrics[key]
        summary.append(f"{key} {value:.3f}" if value is not None else f"{key} —")
    print(" · ".join(summary))
    return metrics


def baseline(weights, imgsz):
    """YOLO26 COCO chưa train, đo trên test của bạn. person được tính là pedestrian."""
    truth, digest = frozen_test()
    model = YOLO(str(weights))
    class_map = {next(i for i, n in model.names.items() if n == coco): ours
                 for coco, ours in zip(COCO_NAMES, CLASSES)}
    predictions = predict(model, sorted(truth), EVAL_CONF, imgsz, class_map)
    return save_evaluation(ROOT / "results/baseline", predictions, truth, digest,
                           {"train_images": 0, "weights": Path(weights).name})


def build_dataset(round_name):
    labels, sources, label_hashes = {}, {}, {}
    for name in ROUNDS[:ROUNDS.index(round_name) + 1]:
        path = ROOT / "labels" / f"{name}.xml"
        if not path.is_file():
            raise SystemExit(f"Thiếu labels/{name}.xml. Import, commit và push trước.")
        raw = path.read_bytes()
        current = load_labels(path, raw=raw)
        labels.update(current)
        sources[name] = len(current)
        label_hashes[name] = hashlib.sha256(raw).hexdigest()
    test = set(split_names("test"))
    if test & set(labels):
        raise SystemExit("Nhãn train chứa ảnh test.")
    if not any(labels.values()):
        raise LabError("Chưa có box train nào. Gán nhãn ảnh train rồi nhập lại XML.")
    directory = ROOT / "out/dataset"
    shutil.rmtree(directory, ignore_errors=True)
    (directory / "images").mkdir(parents=True)
    (directory / "labels").mkdir()
    for name, boxes in labels.items():
        shutil.copy(image_path(name), directory / "images" / name)
        write_text(directory / "labels" / f"{Path(name).stem}.txt", yolo_text(boxes))
    listing = "".join(f"./images/{n}\n" for n in sorted(labels))
    write_text(directory / "train.txt", listing)
    # Ultralytics bắt buộc có khóa val. val=False nên không dùng để chọn model, test không bị đụng đến.
    write_text(directory / "data.yaml", f"path: {directory.as_posix()}\ntrain: train.txt\nval: train.txt\n"
               "names:\n" + "".join(f"  {i}: {c}\n" for i, c in enumerate(CLASSES)))
    return directory, labels, sources, label_hashes


def thumbnail(name, cache={}):
    if name not in cache:
        cache[name] = Image.open(image_path(name)).convert("L").resize((32, 20))
    return cache[name]


def similar(a, b):
    return ImageStat.Stat(ImageChops.difference(thumbnail(a), thumbnail(b))).mean[0] < SIMILAR_LIMIT


def select_next(model, round_name, labeled, imgsz):
    nxt = ROUNDS[ROUNDS.index(round_name) + 1]
    frames = load_frames()
    pool = [n for n in split_names("pool") if n not in labeled]
    predictions = predict(model, pool, SCORE_CONF, imgsz, dict(enumerate(CLASSES)))
    confidences = {n: [b.conf for b in boxes] for n, boxes in predictions.items()}
    # Ảnh đã chọn ở vòng trước nhưng chưa gán kịp vẫn tính là đã dùng.
    used = set(labeled)
    for earlier in ROUNDS[:ROUNDS.index(nxt)]:
        path = ROOT / "selections" / f"{earlier}.txt"
        if path.is_file():
            used.update(read_ids(path))
    picked = select_uncertain(frames, confidences, sorted(used), BUDGET[nxt], similar)
    with open(ROOT / "results" / round_name / "scores.csv", "w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["frame", "uncertainty", "boxes_conf_005", "selected_for"])
        for name in sorted(pool, key=lambda n: (-uncertainty(confidences[n]), n)):
            writer.writerow([name, f"{uncertainty(confidences[name]):.4f}", len(confidences[name]),
                             nxt if name in picked else ""])
    write_text(ROOT / "selections" / f"{nxt}.txt", "".join(f"{n}\n" for n in sorted(picked)))
    write_text(ROOT / "prelabels" / f"{nxt}.xml",
               xml_text({n: [b for b in predictions[n] if b.conf >= MIN_CONF] for n in picked}))
    print(f"Đã chọn {len(picked)} ảnh cho {nxt}.")
    return nxt


def train_round(round_name, weights, config=None):
    config = dict(CONFIG, **(config or {}))
    truth, digest = frozen_test()
    directory, labels, sources, label_hashes = build_dataset(round_name)
    project = ROOT / "out/runs"
    shutil.rmtree(project / round_name, ignore_errors=True)
    # Mỗi vòng train lại từ weight COCO trên toàn bộ nhãn đã có.
    model = YOLO(str(weights))
    model.train(trainer=TransferTrainer, data=str(directory / "data.yaml"), device=device(),
                project=str(project), name=round_name, exist_ok=True, verbose=False, **config)
    last = Path(model.trainer.save_dir) / "weights/last.pt"
    del model
    gc.collect()
    best = YOLO(str(last))
    predictions = predict(best, sorted(truth), EVAL_CONF, config["imgsz"], dict(enumerate(CLASSES)))
    result_dir = ROOT / "results" / round_name
    result_dir.mkdir(parents=True, exist_ok=True)
    model_path = result_dir / "model.pt"
    shutil.copy(last, model_path)
    save_evaluation(result_dir, predictions, truth, digest,
                    {"train_images": len(labels), "images_per_round": sources,
                     "weights": Path(weights).name, "config": config,
                     "model_sha256": file_sha256(model_path), "train_labels_sha256": label_hashes})
    files = [result_dir / name for name in EVALUATION_FILES] + [model_path]
    if round_name != ROUNDS[-1]:
        nxt = select_next(best, round_name, set(labels), config["imgsz"])
        files += [result_dir / "scores.csv", ROOT / "selections" / f"{nxt}.txt",
                  ROOT / "prelabels" / f"{nxt}.xml"]
    return files


def pack(name, files):
    target = ROOT / "out" / f"{name}_results.zip"
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    return target


def run(round_name, weights="yolo26n.pt", config=None):
    files = []
    if round_name == "round0":
        baseline(weights, (config or {}).get("imgsz", CONFIG["imgsz"]))
        files += [ROOT / "results/baseline" / name for name in EVALUATION_FILES]
    files += train_round(round_name, weights, config)
    target = pack(round_name, files)
    print("Kết quả:", target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round", choices=ROUNDS)
    parser.add_argument("--weights", default="yolo26n.pt", help="yolo26n.pt hoặc yolo26s.pt")
    parser.add_argument("--epochs", type=int)
    args = parser.parse_args()
    try:
        run(args.round, args.weights, {"epochs": args.epochs} if args.epochs else None)
    except LabError as error:
        raise SystemExit(f"Lỗi. {error}") from None
