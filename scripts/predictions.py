"""Read prediction caches and maintain the frozen test checkpoint."""
import hashlib
import json
import re
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile
from zlib import compress, decompressobj, error as CompressionError

from boxes import Box, MIN_CONF, box_issues, number, parse_xml, validate
from common import (ROOT, LabError, archive_member, atomic_write, csv_rows, csv_text, json_text,
                    write_text)

MODELS = ("M0", "M1", "M2")
SOURCES = ("own", "reference")
SCORE_FIELDS = ("frame", "max_conf", "score")
PREDICTION_FIELDS = ("frame", "label", "x1", "y1", "x2", "y2", "conf")
REFERENCE = ROOT / "data/reference.zip"
ENCODED_TEST = "test_predictions.bin"
TEST_CSV = "test_predictions.csv"
TEST_LIMIT = 16_000_000


def encode_test_predictions(data):
    return bytes(byte ^ 0xA7 for byte in compress(data, level=9))


def decode_test_predictions(data):
    try:
        decoder = decompressobj()
        decoded = decoder.decompress(bytes(byte ^ 0xA7 for byte in data), TEST_LIMIT + 1)
        if len(decoded) <= TEST_LIMIT and decoder.eof and not decoder.unused_data:
            return decoded
    except CompressionError:
        pass
    raise LabError("Dự đoán test trong cache bị hỏng. Dùng lại data/reference.zip của lớp.")


@contextmanager
def freeze_lock(root):
    directory = root / "out/frozen"
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / ".writing"
    try:
        lock.mkdir()
    except FileExistsError:
        raise LabError("Đang ghi bản test. Chờ lệnh kia kết thúc rồi thử lại. Nếu lệnh bị ngắt, "
                       "xóa thư mục trống out/frozen/.writing trước khi chạy lại.") from None
    try:
        yield
    finally:
        lock.rmdir()


def frozen_test(root, expected):
    directory = root / "out/frozen"
    path = directory / "test.xml"
    digest_path = directory / "test.sha256"
    if not path.is_file() or not digest_path.is_file():
        raise LabError("Cần chốt nhãn test trước. Chạy lab.py qc test với XML đã duyệt.")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest_path.read_text(encoding="utf-8-sig").strip() != digest:
        raise LabError("SHA-256 của test đã chốt không khớp. Khôi phục bản chốt trước khi chạy tiếp.")
    marker = directory / "predictions_opened.sha256"
    if marker.exists() and marker.read_text(encoding="utf-8-sig").strip() != digest:
        raise LabError("Test đã đổi sau khi mở dự đoán. Khôi phục bản test đã dùng lúc mở dự đoán.")
    images = parse_xml(data)
    if not images or list(images) != sorted(expected)[:len(images)] or validate(images, images):
        raise LabError("Test đã chốt sai định dạng hoặc sai thứ tự ảnh. Khôi phục bản test đã chốt.")
    return images, digest


def write_frozen_test(root, data):
    directory = root / "out/frozen"
    path = directory / "test.xml"
    digest_path = directory / "test.sha256"
    marker = directory / "predictions_opened.sha256"
    digest = hashlib.sha256(data).hexdigest()
    if marker.exists() and marker.read_text(encoding="utf-8-sig").strip() != digest:
        raise LabError("Bản test đã dùng cho dự đoán hoặc pack Colab. "
                       "Khôi phục test.xml ban đầu để đánh giá mọi model.")
    replaced = path.exists() and path.read_bytes() != data
    atomic_write(path, data)
    write_text(digest_path, digest + "\n")
    return replaced


def freeze(root, data):
    with freeze_lock(root):
        return write_frozen_test(root, data)


@contextmanager
def prediction_checkpoint(root, expected):
    with freeze_lock(root):
        images, digest = frozen_test(root, expected)
        yield images, digest
        write_text(root / "out/frozen/predictions_opened.sha256", digest + "\n")


def prediction_rows(predictions):
    for name, boxes in sorted(predictions.items()):
        for box in boxes:
            yield dict(zip(PREDICTION_FIELDS, (name, box.label, *box.coords, box.conf)))


def prediction_csv(predictions):
    return csv_text(PREDICTION_FIELDS, prediction_rows(predictions))


def maxima(predictions):
    return {name: max((box.conf for box in boxes if box.conf >= MIN_CONF), default=None)
            for name, boxes in predictions.items()}


def score_csv(predictions):
    return csv_text(SCORE_FIELDS, (
        {"frame": name, "max_conf": confidence, "score": 1 - (confidence or 0)}
        for name, confidence in sorted(maxima(predictions).items())
    ))


def read_predictions(data, member, expected):
    rows = csv_rows(data.decode("utf-8-sig"), PREDICTION_FIELDS, Path(member).name)
    predictions = {name: [] for name in sorted(expected)}
    for row in rows:
        name = row["frame"]
        if name not in predictions:
            raise LabError(f"{member} chứa ID ảnh ngoài split. Dùng ZIP của đúng bộ ảnh.")
        box = Box(row["label"], *(number(row[key]) for key in PREDICTION_FIELDS[2:]))
        if box_issues(box) or not 0 <= box.conf <= 1:
            raise LabError(f"Dự đoán của {name} sai lớp, tọa độ hoặc confidence. Tạo lại ZIP model.")
        predictions[name].append(box)
    return predictions


def check_scores(archive, member, predictions):
    rows = csv_rows(archive_member(archive, member).decode("utf-8-sig"),
                    SCORE_FIELDS, "scores.csv")
    expected = maxima(predictions)
    seen = set()
    for row in rows:
        name = row["frame"]
        if name not in expected or name in seen:
            raise LabError("scores.csv chứa sai ID hoặc ID trùng. Tạo lại ZIP model.")
        seen.add(name)
        confidence = expected[name]
        score = number(row["score"])
        actual = number(row["max_conf"])
        confidence_ok = not row["max_conf"] if confidence is None else (
            0 <= actual <= 1 and abs(actual - confidence) <= 1e-6
        )
        if not confidence_ok or not (0 <= score <= 1 and abs(score - (1 - (confidence or 0))) <= 1e-6):
            raise LabError(f"Điểm của {name} không khớp dự đoán. Tạo lại scores.csv.")
    if seen != expected.keys():
        raise LabError("scores.csv cần một dòng cho mỗi frame pool. Tạo lại ZIP model.")


def load_model(path, model, test, pool=None, test_digest=None, *, read_test=True):
    if model not in MODELS:
        raise LabError("Chọn model M0, M1 hoặc M2.")
    with ZipFile(path) as archive:
        prefix = "" if "meta.json" in archive.namelist() else f"{model}/"
        try:
            meta = json.loads(archive_member(archive, prefix + "meta.json", 32_000).decode("utf-8-sig"))
        except (ValueError, RecursionError):
            raise LabError("meta.json thiếu thông tin model. Dùng ZIP được xuất ở vòng tương ứng.") from None
        if (not isinstance(meta, dict) or meta.get("schema_version") != 1
                or meta.get("model") != model or meta.get("model_source") not in SOURCES):
            raise LabError(f"ZIP không đúng model {model}. Chọn lại ZIP của mốc này.")
        keys = ["schema_version", "model", "model_source"]
        if "test_sha256" in meta:
            embedded_digest = meta["test_sha256"]
            if (not isinstance(embedded_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", embedded_digest)
                    or (test_digest is not None and embedded_digest != test_digest)):
                raise LabError(f"ZIP {model} không khớp test đã chốt. Dùng ZIP từ pack của bản test này.")
            keys.append("test_sha256")
        meta = {key: meta[key] for key in keys}
        pool_predictions = None
        if pool is not None:
            member = prefix + "pool_predictions.csv"
            if member not in archive.namelist():
                raise LabError(f"ZIP {model} thiếu dự đoán pool. Dùng ZIP {model} có dự đoán pool."
                               + (" Đặt M2_SCORE_POOL = True trong Colab cho R3." if model == "M2" else ""))
            pool_predictions = read_predictions(archive_member(archive, member), member, pool)
            check_scores(archive, prefix + "scores.csv", pool_predictions)
        test_predictions = None
        if read_test:
            member = prefix + ENCODED_TEST
            if member in archive.namelist():
                if not test_digest or not re.fullmatch(r"[0-9a-f]{64}", test_digest):
                    raise LabError("Cần chốt test trước khi mở dự đoán replay. Chạy lab.py qc test.")
                data = decode_test_predictions(archive_member(archive, member, TEST_LIMIT))
            else:
                member = prefix + TEST_CSV
                data = archive_member(archive, member, TEST_LIMIT)
            test_predictions = read_predictions(data, member, test)
    return meta, test_predictions, pool_predictions


def write_model(archive, meta, test_predictions, pool_predictions):
    archive.writestr("meta.json", json_text(meta))
    archive.writestr(TEST_CSV, prediction_csv(test_predictions))
    if pool_predictions is not None:
        archive.writestr("pool_predictions.csv", prediction_csv(pool_predictions))
        archive.writestr("scores.csv", score_csv(pool_predictions))
