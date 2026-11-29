"""Train and infer with the same configuration in Colab and the reference build."""

import gc
import platform
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import torch
import ultralytics
from ultralytics import YOLO, settings
from ultralytics.models.yolo.detect import DetectionTrainer

from boxes import Box, CLASSES, MIN_CONF, box_issues
from common import HEIGHT, WIDTH, LabError

CONFIG = {
    "epochs": 6, "imgsz": 480, "batch": 8, "seed": 19, "freeze": 23,
    "optimizer": "AdamW", "lr0": 0.0004, "lrf": 0.1, "warmup_epochs": 0,
    "nbs": 8, "weight_decay": 0.0005, "mosaic": 0.0, "mixup": 0.0,
    "scale": 0.0, "translate": 0.0, "fliplr": 0.0, "hsv_h": 0.0,
    "hsv_s": 0.0, "hsv_v": 0.0, "amp": False, "workers": 0,
    "plots": False, "deterministic": True, "val": True,
}
HEAD_INIT = "coco_car_truck_person"
COCO_LABELS = ("car", "truck", "person")
INFERENCE_BATCH = 8

settings.update(dict.fromkeys(
    ("sync", "clearml", "comet", "dvc", "mlflow", "raytune", "tensorboard", "wandb"),
    False,
))


class TransferTrainer(DetectionTrainer):
    def get_model(self, cfg=None, weights=None, verbose=True):
        model = super().get_model(cfg, weights, verbose)
        if weights is None or tuple(self.data["names"].values()) != CLASSES:
            raise LabError("Cần weight YOLO26n và ba lớp của lớp học. Tạo lại pack.")
        source = weights.model[-1]
        target = model.model[-1]
        channels = [next(index for index, name in weights.names.items() if name == label)
                    for label in COCO_LABELS]
        # Keep the pretrained intermediate channels and select three output rows
        # in both YOLO26 classification branches. The box regressors already transfer.
        for attribute in ("cv3", "one2one_cv3"):
            branches = deepcopy(getattr(source, attribute)).float()
            for branch in branches:
                classifier = branch[-1]
                reduced = torch.nn.Conv2d(classifier.in_channels, len(channels), 1)
                with torch.no_grad():
                    reduced.weight.copy_(classifier.weight[channels])
                    reduced.bias.copy_(classifier.bias[channels])
                branch[-1] = reduced
            setattr(target, attribute, branches)
        return model


def versions():
    return {"python": platform.python_version(), "torch": str(torch.__version__),
            "ultralytics": ultralytics.__version__}


def train(data_yaml, weights, output, device, config=None, head_init=HEAD_INIT):
    args = dict(CONFIG if config is None else config)
    batch = args.pop("batch")
    if not Path(weights).is_file():
        raise LabError("Thiếu weight YOLO26n. Chạy lại ô chuẩn bị hoặc chuyển sang replay.")
    trainer = TransferTrainer if head_init == HEAD_INIT else DetectionTrainer
    started = perf_counter()
    for size in (batch, batch // 2, batch // 4):
        if size < 1:
            break
        model = YOLO(str(weights), task="detect")
        try:
            # The dataset checker can fetch a font even when plots are disabled.
            with patch("ultralytics.data.utils.check_font", return_value=None):
                model.train(trainer=trainer, data=str(data_yaml.resolve()), device=device,
                            project=str(output.resolve()), name=f"batch_{size}", exist_ok=False,
                            batch=size, verbose=False, **args)
            actual_batch = model.trainer.batch_size
            return model, actual_batch, perf_counter() - started
        except RuntimeError as error:
            if device in ("cpu", "mps") or "out of memory" not in str(error).lower():
                raise
            # Discard the failed run and start again from the same local weight.
            model = None
        gc.collect()
        torch.cuda.empty_cache()
        if size > batch // 4:
            print(f"GPU thiếu bộ nhớ. Đang thử lại với batch {size // 2}.")
    raise LabError("GPU thiếu bộ nhớ sau khi giảm batch. Chuyển sang replay.")


def predict(model, directory, names, device):
    predictions = dict.fromkeys(sorted(names))
    ordered = list(predictions)
    for start in range(0, len(ordered), INFERENCE_BATCH):
        paths = [str(directory / name) for name in ordered[start:start + INFERENCE_BATCH]]
        for result in model.predict(paths, device=device, imgsz=CONFIG["imgsz"], conf=MIN_CONF,
                                    stream=True, verbose=False, save=False):
            name = Path(result.path).name
            if name not in predictions or predictions[name] is not None or tuple(result.orig_shape) != (HEIGHT, WIDTH):
                raise LabError("Kết quả dự đoán không khớp ảnh đầu vào. Tạo lại pack.")
            found = []
            for x1, y1, x2, y2, conf, category in result.boxes.data.cpu().tolist():
                box = Box(CLASSES[int(category)], min(WIDTH, max(0, x1)), min(HEIGHT, max(0, y1)),
                          min(WIDTH, max(0, x2)), min(HEIGHT, max(0, y2)), conf)
                if MIN_CONF <= conf <= 1 and not box_issues(box):
                    found.append(box)
            predictions[name] = found
    if any(boxes is None for boxes in predictions.values()):
        raise LabError("Thiếu kết quả dự đoán cho một số ảnh. Chạy lại vòng.")
    return predictions


def model_meta(model, source, device, training_batch, seconds, config, head_init=HEAD_INIT):
    return {"schema_version": 1, "model": model, "model_source": source,
            "versions": versions(), "initial_weights": "yolo26n.pt", "head_init": head_init,
            "training_labels": "unreviewed_source_drafts" if source == "reference" else "qc_release",
            "training_config": config, "actual_batch": training_batch,
            "device": "cuda" if isinstance(device, int) else device,
            "training_seconds": round(seconds, 3)}
