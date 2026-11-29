"""Chia ảnh theo recording và đo số cặp frame gần nhau bị tách."""
import random
import traceback
from collections import Counter
from itertools import groupby
from pathlib import Path

from common import (ROOT, SPLITS, LabError, Parser, check_workdir, ids_text, json_text, load_frames,
                    read_ids, run_cli, write_text)

RECORDINGS = {
    "test": ("R04", "R05", "R06"),
    "seed_train": ("R02", "R09"),
    "seed_val": ("R10",),
}


def student_roles(frames):
    try:
        from student_split import assign_roles

        return assign_roles(frames, RECORDINGS)
    except BaseException as error:
        path = str(Path(__file__).with_name("student_split.py"))
        locations = [frame.lineno for frame in traceback.extract_tb(error.__traceback__)
                     if frame.filename == path]
        # An import can fail before any line in the student file runs.
        line = locations[-1] if locations else (getattr(error, "lineno", None) or 1)
        raise LabError(f"scripts/student_split.py, dòng {line} ({type(error).__name__}). "
                       "Kiểm tra cú pháp, thụt lề và tên hàm assign_roles. "
                       "Sửa lỗi rồi chạy lại scripts/split.py.") from None


def recording_groups(frames):
    counts = Counter(code for codes in RECORDINGS.values() for code in codes)
    known = {frame.recording for frame in frames.values()}
    if any(value != 1 for value in counts.values()) or not counts.keys() <= known:
        raise LabError("Danh sách mã recording sai hoặc giao nhau. Khôi phục cấu hình của lớp.")
    return {**{role: set(codes) for role, codes in RECORDINGS.items()}, "pool": known - counts.keys()}


def validate_split(frames, buckets):
    expected_groups = recording_groups(frames)
    names = [name for role in SPLITS for name in buckets[role]]
    if (len(names) != len(frames) or set(names) != frames.keys()
            or any(not buckets[role] for role in SPLITS)):
        raise LabError("Split thiếu ảnh, trùng ảnh hoặc sai ID. Sửa TODO trong scripts/student_split.py "
                       "rồi chạy lại scripts/split.py.")
    for role in SPLITS:
        actual_group = {frames[name].recording for name in buckets[role]}
        if actual_group != expected_groups[role]:
            raise LabError("Split có ảnh sai vai trò hoặc recording giao nhau. "
                           "Sửa TODO trong scripts/student_split.py rồi chạy lại scripts/split.py.")


def load_split(root):
    try:
        buckets = {role: read_ids(root / "out/split" / f"{role}.txt") for role in SPLITS}
    except FileNotFoundError:
        raise LabError("Thiếu danh sách split. Điền TODO trong scripts/student_split.py rồi chạy lại scripts/split.py "
                       "từ thư mục chứa scripts và data.") from None
    validate_split(load_frames(root), buckets)
    return buckets


def leakage(frames, test):
    def chronology(name):
        frame = frames[name]
        return frame.recording, frame.t_s

    ordered = sorted(frames, key=chronology)
    pairs = []
    for _, group in groupby(ordered, key=lambda name: frames[name].recording):
        names = list(group)
        pairs.extend((left, right) for left, right in zip(names, names[1:])
                     if frames[right].t_s - frames[left].t_s <= 3)
    shuffled = ordered.copy()
    random.Random(19).shuffle(shuffled)
    random_test = set(shuffled[:len(test)])
    return {
        "test_frames": len(test),
        "adjacent_pairs_within_3s": len(pairs),
        "random_crossing_pairs": sum((left in random_test) != (right in random_test) for left, right in pairs),
        "group_crossing_pairs": sum((left in test) != (right in test) for left, right in pairs),
    }


def split_summary(frames, buckets):
    return {"frames_by_split": {role: len(buckets[role]) for role in SPLITS},
            **leakage(frames, set(buckets["test"]))}


def main():
    Parser(description=__doc__).parse_args()
    check_workdir()
    frames = load_frames(ROOT)
    roles = student_roles(frames)
    if roles is None:
        raise LabError("Chưa điền TODO trong scripts/student_split.py. Điền hàm assign_roles "
                       "rồi chạy lại scripts/split.py.")
    if (not isinstance(roles, dict) or roles.keys() != frames.keys()
            or any(role not in SPLITS for role in roles.values())):
        raise LabError("Kết quả TODO cần một vai trò hợp lệ cho từng ID ảnh. "
                       "Sửa assign_roles trong scripts/student_split.py rồi chạy lại scripts/split.py.")
    buckets = {role: sorted(name for name in frames if roles[name] == role) for role in SPLITS}
    validate_split(frames, buckets)
    directory = ROOT / "out/split"
    for role, names in buckets.items():
        write_text(directory / f"{role}.txt", ids_text(names))
        print(f"{role}: {len(names)} ảnh")
    summary = split_summary(frames, buckets)
    write_text(directory / "summary.json", json_text(summary))
    total = summary["adjacent_pairs_within_3s"]
    print(f"Cặp gần nhau bị chia cắt khi xáo trộn: {summary['random_crossing_pairs']}/{total}.")
    print(f"Cặp gần nhau bị chia cắt khi chia theo recording: {summary['group_crossing_pairs']}/{total}.")


if __name__ == "__main__":
    raise SystemExit(run_cli(main))
