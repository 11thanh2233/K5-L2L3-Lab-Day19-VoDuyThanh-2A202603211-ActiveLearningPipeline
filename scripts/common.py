"""Shared paths, input checks and file writing for the Day 19 commands."""
import argparse
import csv
import io
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal, DecimalException
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile
from zlib import error as ZipDataError

ROOT = Path(__file__).resolve().parents[1]
FRAME = re.compile(r"d19_[0-9]{3}\.jpg")
RECORDING = re.compile(r"R[0-9]{2}")
BATCHES = ("test", "seed", "r1", "r2", "r3")
SPLITS = ("test", "seed_train", "seed_val", "pool")
WIDTH, HEIGHT = 480, 300


class LabError(ValueError):
    pass


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, add_help=True, **kwargs):
        super().__init__(*args, add_help=False, **kwargs)
        self._positionals.title = "Tham số vị trí"
        self._optionals.title = "Tùy chọn"
        if add_help:
            self.add_argument("-h", "--help", action="help", help="Xem cú pháp và các tùy chọn.")

    def format_usage(self):
        return super().format_usage().replace("usage: ", "Cú pháp: ", 1)

    def format_help(self):
        return super().format_help().replace("usage: ", "Cú pháp: ", 1)

    def error(self, message):
        self.exit(2, f"Lệnh hoặc tham số chưa hợp lệ. Xem cú pháp với {self.prog} --help.\n")


def run_cli(main):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        return main()
    except LabError as error:
        print(f"Lỗi. {error}", file=sys.stderr)
    except FileNotFoundError as error:
        name = Path(error.filename).name if error.filename else "tệp đầu vào"
        print(f"Thiếu {name}. Chạy từ thư mục chứa scripts và data. Kiểm tra đường dẫn và bước tạo tệp.",
              file=sys.stderr)
    except PermissionError as error:
        name = Path(error.filename2 or error.filename).name if error.filename else "tệp"
        print(f"Không truy cập được {name}. Đóng tệp trong Excel hoặc ứng dụng khác, "
              "kiểm tra quyền đọc và ghi rồi chạy lại.", file=sys.stderr)
    except (BadZipFile, ZipDataError, EOFError):
        print("ZIP hỏng hoặc chưa tải đủ. Dùng lại ZIP của lớp hoặc xuất lại ZIP từ CVAT hay Colab.",
              file=sys.stderr)
    except (OSError, UnicodeError, csv.Error, RuntimeError, DecimalException):
        print("Không đọc hoặc ghi được tệp. Kiểm tra định dạng UTF-8, ZIP và quyền ghi rồi thử lại.",
              file=sys.stderr)
    return 1


def check_workdir():
    if Path.cwd() != ROOT:
        raise LabError("Chạy lệnh từ thư mục chứa scripts và data rồi thử lại.")


def check_split_code():
    from split import student_roles

    student_roles(load_frames(ROOT))


def decimal(value, message):
    try:
        parsed = Decimal(value)
    except (DecimalException, TypeError, ValueError):
        raise LabError(message) from None
    if not parsed.is_finite():
        raise LabError(message)
    return parsed


def csv_rows(text, fields, name):
    """Read comma or semicolon CSV, allowing empty Excel columns on the right."""
    stream = io.StringIO(text.lstrip("\ufeff"), newline="")
    header_line = stream.readline()
    delimiter = csv_delimiter(header_line)
    stream.seek(0)
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    try:
        header = [value.strip() for value in next(reader, [])]
        while header and not header[-1]:
            header.pop()
        if len(header) != len(fields) or set(header) != set(fields):
            raise LabError(f"{name} sai cột. Giữ các cột {', '.join(fields)}.")
        rows = []
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            if len(row) < len(header) or any(cell.strip() for cell in row[len(header):]):
                raise LabError(f"Dòng {reader.line_num} của {name} sai số cột. Kiểm tra lại CSV.")
            rows.append(dict(zip(header, (cell.strip() for cell in row))))
    except csv.Error:
        raise LabError(f"{name} sai định dạng CSV. Lưu lại dưới dạng CSV UTF-8.") from None
    return rows


def csv_delimiter(text):
    header = text.split("\n", 1)[0]
    return ";" if header.count(";") > header.count(",") else ","


def read_utf8(path):
    try:
        text = path.read_text(encoding="utf-8-sig")
        if "\x00" not in text:
            return text
    except UnicodeError:
        pass
    format_hint = "CSV UTF-8" if path.suffix == ".csv" else "UTF-8"
    raise LabError(f"{path.name} sai mã hóa. Mở tệp trong trình soạn thảo và lưu lại dưới dạng {format_hint}.")


def read_csv(path, fields):
    return csv_rows(read_utf8(path), fields, path.name)


def csv_text(fields, rows, delimiter=",", lineterminator="\n"):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter=delimiter, lineterminator=lineterminator)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, RecursionError):
        raise LabError(f"{path.name} sai định dạng JSON. Tạo lại tệp từ bước trước.") from None


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def write_text(path, content):
    atomic_write(path, content.encode("utf-8"))


@dataclass(frozen=True)
class Frame:
    recording: str
    t_s: Decimal


def load_frames(root):
    frames = {}
    times = set()
    for row in read_csv(root / "data/frames.csv", ("frame", "recording", "t_s")):
        name, recording = row["frame"], row["recording"]
        timestamp = decimal(row["t_s"], "Mốc t_s sai. Dùng lại data/frames.csv của lớp.")
        pair = (recording, timestamp)
        if (not FRAME.fullmatch(name) or not RECORDING.fullmatch(recording)
                or name in frames or timestamp < 0 or pair in times):
            raise LabError("data/frames.csv có ID hoặc mốc thời gian sai. Dùng lại tệp của lớp.")
        frames[name] = Frame(*pair)
        times.add(pair)
    if not frames:
        raise LabError("data/frames.csv trống. Dùng lại tệp của lớp.")
    return frames


def read_ids(path):
    names = [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines()
             if line.strip()]
    if len(set(names)) != len(names) or any(not FRAME.fullmatch(name) for name in names):
        raise LabError(f"{path.name} có ID sai hoặc trùng. Tạo lại danh sách từ bước trước.")
    return names


def ids_text(names):
    return "".join(f"{name}\n" for name in names)


def archive_member(archive, name, limit=16_000_000):
    matches = [item for item in archive.infolist() if item.filename == name]
    if len(matches) != 1 or matches[0].file_size > limit or matches[0].flag_bits & 1:
        raise LabError(f"Thành phần {name} thiếu, trùng, bị khóa hoặc quá lớn. Dùng lại ZIP đúng định dạng.")
    return archive.read(matches[0])


def write_zip(path, fill):
    from zipfile import ZIP_DEFLATED, ZipFile

    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.close()
            with ZipFile(temporary, "w", compresslevel=6, compression=ZIP_DEFLATED) as archive:
                fill(archive)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
