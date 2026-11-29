"""Chọn frame pool theo confidence và khoảng cách giữa các frame."""
from pathlib import Path

from boxes import MIN_CONF, blank_images, xml_text
from common import (ROOT, LabError, Parser, check_split_code, check_workdir, csv_text, ids_text, json_text, load_frames,
                    read_csv, read_ids, run_cli, write_text, write_zip)
from predictions import REFERENCE, load_model, maxima, prediction_checkpoint, score_csv, write_model

ROUND_MODELS = {"r1": "M0", "r2": "M1", "r3": "M2"}
MIN_GAP = 3
MAX_NO_DETECTION = 2
REJECT_FIELDS = ("frame", "reason", "near_frame", "note")


def nearby(frames, name, selected):
    target = frames[name]
    return next((other for other in selected if target.recording == frames[other].recording
                 and abs(target.t_s - frames[other].t_s) < MIN_GAP), "")


def select(frames, predictions, previous, n=16, excluded=None):
    excluded = excluded or {}
    confidence = maxima(predictions)
    ordered = sorted(predictions, key=lambda name: (confidence[name] or 0, name))
    picked, rejects, deferred = [], {}, []
    empty = 0
    previous_set = set(previous)
    for name in ordered:
        near, note = "", ""
        if name in previous_set:
            reason = "previous_round"
        elif name in excluded:
            reason, note = "manual_exclusion", excluded[name]
        elif len(picked) >= n:
            reason = "batch_full"
        elif confidence[name] is None and empty >= MAX_NO_DETECTION:
            reason = "no_detection_cap"
            deferred.append(name)
        elif near := nearby(frames, name, previous):
            reason = "gap_previous"
        elif near := nearby(frames, name, picked):
            reason = "gap_current"
        else:
            picked.append(name)
            empty += confidence[name] is None
            continue
        rejects[name] = dict(zip(REJECT_FIELDS, (name, reason, near, note)))
    for name in deferred:
        if len(picked) >= n:
            break
        if near := nearby(frames, name, previous):
            rejects[name].update(reason="gap_previous", near_frame=near)
        elif near := nearby(frames, name, picked):
            rejects[name].update(reason="gap_current", near_frame=near)
        else:
            picked.append(name)
            del rejects[name]
    return picked, [rejects[name] for name in ordered if name in rejects]


def validate_picks(frames, pool, previous, names):
    available = set(pool)
    if not names or not (set(previous) | set(names)) <= available or len(set(names)) != len(names):
        raise LabError("picked.txt thiếu ảnh, trùng ảnh hoặc có ảnh ngoài pool. Chọn lại bằng pick.py.")
    seen = list(previous)
    for name in names:
        if name in seen or nearby(frames, name, seen):
            raise LabError(f"{name} trùng ảnh hoặc cách ảnh đã chọn dưới 3 giây. Chọn lại bằng pick.py.")
        seen.append(name)


def round_path(root, round_name):
    return root / "out/rounds" / round_name


def prior_picks(root, round_name, frames, pool):
    previous = []
    for earlier in ROUND_MODELS:
        if earlier == round_name:
            break
        try:
            names = read_ids(round_path(root, earlier) / "picked.txt")
        except FileNotFoundError:
            raise LabError(f"Thiếu picked.txt của {earlier}. Chạy scripts/pick.py --round {earlier} "
                           "từ thư mục chứa scripts và data.") from None
        validate_picks(frames, pool, previous, names)
        previous.extend(names)
    return previous


def batch_prelabels(picks, predictions):
    images = blank_images(picks)
    for name, image in images.items():
        seen = set()
        for box in predictions[name]:
            signature = box.coords
            if box.conf >= MIN_CONF and signature not in seen:
                image.boxes.append(box)
                seen.add(signature)
    return images


def round_evidence(picked, rejects, predictions):
    return {"picked.txt": ids_text(picked), "rejects.csv": csv_text(REJECT_FIELDS, rejects),
            "prelabels.xml": xml_text(batch_prelabels(picked, predictions), source="auto")}


def create_round(root, round_name, model_path, n, exclusion_path=None):
    from split import load_split

    frames = load_frames(root)
    buckets = load_split(root)
    pool = buckets["pool"]
    previous = prior_picks(root, round_name, frames, pool)
    if n < 1 or n > len(pool):
        raise LabError(f"Chọn giá trị --n từ 1 đến {len(pool)} rồi chạy lại.")
    if (root / "out/labels" / f"{round_name}.xml").exists():
        raise LabError("Vòng này đã có nhãn qua QC. Dùng danh sách picked.txt đã lưu.")
    later_rounds = list(ROUND_MODELS)[list(ROUND_MODELS).index(round_name) + 1:]
    if any((round_path(root, name) / "picked.txt").exists() for name in later_rounds):
        raise LabError("Vòng sau đã dùng danh sách này. Giữ nguyên picked.txt đã lưu.")
    excluded = {}
    if exclusion_path:
        for row in read_csv(exclusion_path, ("frame", "reason")):
            name = row["frame"]
            if name not in pool or name in excluded or not row["reason"]:
                raise LabError("Sửa CSV loại ảnh rồi chạy lại. Giữ mỗi ID pool một lần và điền lý do.")
            excluded[name] = row["reason"]
    if not model_path.is_file():
        raise LabError("Thiếu ZIP dự đoán. Chạy từ thư mục chứa scripts và data. Kiểm tra đường dẫn ZIP.")
    with prediction_checkpoint(root, buckets["test"]) as (_, digest):
        meta, test_predictions, pool_predictions = load_model(
            model_path, ROUND_MODELS[round_name], buckets["test"], pool, test_digest=digest
        )
    picked, rejects = select(frames, pool_predictions, previous, n, excluded)
    if not picked:
        raise LabError("Không còn ảnh đủ điều kiện. Kiểm tra lại danh sách loại ảnh và các vòng trước.")
    directory = round_path(root, round_name)
    selected_files = round_evidence(picked, rejects, pool_predictions)

    def fill(archive):
        write_model(archive, meta, test_predictions, pool_predictions)
        for name, content in selected_files.items():
            archive.writestr(name, content)

    write_zip(directory.with_suffix(".zip"), fill)
    for name, content in selected_files.items():
        write_text(directory / name, content)
    write_text(directory / "scores.csv", score_csv(pool_predictions))
    write_text(directory / "meta.json", json_text(meta))
    qc_path = root / "out/qc" / f"{round_name}.json"
    qc_path.unlink(missing_ok=True)
    print(f"Đã chọn {len(picked)}/{n} ảnh cho {round_name}. Model {meta['model']} ({meta['model_source']}).")
    if len(picked) < n:
        print("Pool còn ít ảnh đủ điều kiện. Ghi số ảnh thực chọn vào báo cáo.")
    print(f"Xem danh sách và lý do loại tại out/rounds/{round_name}/.")
    return picked


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("zip", nargs="?", type=Path, default=REFERENCE, metavar="ZIP",
                        help="ZIP Colab hoặc cache dự đoán. Mặc định là data/reference.zip.")
    parser.add_argument("--round", choices=ROUND_MODELS, default="r1", help="Vòng chọn ảnh.")
    parser.add_argument("--n", type=int, default=16, help="Số ảnh cần chọn. Mặc định là 16.")
    parser.add_argument("--exclude", type=Path, metavar="CSV", help="CSV gồm frame và reason.")
    args = parser.parse_args()
    check_workdir()
    check_split_code()
    create_round(ROOT, args.round, args.zip, args.n, args.exclude)


if __name__ == "__main__":
    raise SystemExit(run_cli(main))
