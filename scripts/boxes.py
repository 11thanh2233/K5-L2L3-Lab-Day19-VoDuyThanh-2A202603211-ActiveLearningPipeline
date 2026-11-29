"""CVAT 1.1 boxes, validation, and YOLO label conversion."""
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import PurePosixPath
from zipfile import ZipFile

from common import FRAME, HEIGHT, WIDTH, LabError, archive_member, write_text

CLASSES = ("car", "truck", "pedestrian")
CLASS_ID = {label: index for index, label in enumerate(CLASSES)}
MIN_HEIGHT = 16
HEIGHT_TOLERANCE = 1e-9
DUPLICATE_IOU = 0.90
MIN_CONF = 0.25
COORDS = ("xtl", "ytl", "xbr", "ybr")
XML_LIMIT = 16_000_000


@dataclass(frozen=True)
class Box:
    label: str
    x1: float
    y1: float
    x2: float
    y2: float
    conf: float | None = None
    rotation: float = 0

    @property
    def coords(self):
        return self.x1, self.y1, self.x2, self.y2


@dataclass
class ImageLabels:
    width: int
    height: int
    boxes: list[Box]
    reviewed: bool | None = None


def blank_images(names):
    return {name: ImageLabels(WIDTH, HEIGHT, []) for name in names}


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError, OverflowError):
        return math.nan


def read_xml(path):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            members = [name for name in archive.namelist() if PurePosixPath(name).name == "annotations.xml"
                       and not name.endswith("/")]
            if len(members) != 1:
                raise LabError("ZIP cần đúng một tệp annotations.xml. Xuất lại ở định dạng CVAT for images 1.1.")
            return parse_xml(archive_member(archive, members[0], XML_LIMIT))
    if path.suffix.lower() != ".xml" or path.stat().st_size > XML_LIMIT:
        raise LabError("Cần XML từ editor hoặc ZIP CVAT for images 1.1 có tệp annotations.xml.")
    return parse_xml(path.read_bytes())


def parse_xml(data):
    if b"\x00" in data or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise LabError("XML cần dùng UTF-8. Xuất lại từ editor hoặc CVAT.")
    try:
        doc = ET.fromstring(data.decode("utf-8-sig"))
    except (ET.ParseError, UnicodeError, ValueError):
        raise LabError("XML sai định dạng. Xuất lại từ editor hoặc CVAT.") from None
    if (doc.tag != "annotations" or doc.findtext("version") != "1.1"
            or any(child.tag not in {"version", "meta", "image"} for child in doc)):
        raise LabError("Chọn định dạng CVAT for images 1.1 khi xuất nhãn.")
    images = {}
    for image in doc.findall("image"):
        name = image.get("name", "")
        if not FRAME.fullmatch(name):
            raise LabError("XML có tên ảnh sai. Mở đúng lô và giữ nguyên tên ảnh.")
        if name in images:
            raise LabError(f"Ảnh {name} bị lặp trong XML. Xuất lại mỗi ảnh một lần.")
        reviewed = image.get("reviewed")
        if reviewed not in (None, "0", "1"):
            raise LabError(f"Dấu duyệt của {name} sai. Mở đúng lô và xuất lại XML.")
        try:
            width, height = int(image.get("width", "")), int(image.get("height", ""))
        except ValueError:
            width, height = 0, 0
        boxes = []
        for box in image:
            if box.tag != "box":
                raise LabError(f"{name} có hình ngoài bounding box. Sửa lại rồi xuất XML.")
            boxes.append(Box(box.get("label", ""), *(number(box.get(key)) for key in COORDS),
                             rotation=number(box.get("rotation", "0"))))
        images[name] = ImageLabels(width, height, boxes, None if reviewed is None else reviewed == "1")
    return images


def xml_text(images, source="manual"):
    doc = ET.Element("annotations")
    ET.SubElement(doc, "version").text = "1.1"
    for index, (name, image) in enumerate(sorted(images.items())):
        element = ET.SubElement(doc, "image", id=str(index), name=name,
                                width=str(image.width), height=str(image.height))
        if image.reviewed is not None:
            element.set("reviewed", str(int(image.reviewed)))
        for box in image.boxes:
            bounds = dict(zip(COORDS, (str(value) for value in box.coords)))
            if box.rotation != 0:
                bounds["rotation"] = str(box.rotation)
            ET.SubElement(element, "box", label=box.label, occluded="0", source=source,
                          z_order="0", **bounds)
    ET.indent(doc, space="  ")
    return ET.tostring(doc, encoding="unicode", xml_declaration=True) + "\n"


def write_xml(path, images, source="manual"):
    write_text(path, xml_text(images, source))


def box_issues(box, width=WIDTH, height=HEIGHT):
    issues = []
    if box.label not in CLASS_ID:
        issues.append("lớp sai")
    if box.rotation != 0:
        issues.append("box bị xoay")
    if not all(math.isfinite(value) for value in box.coords):
        issues.append("tọa độ thiếu hoặc không hữu hạn")
    else:
        if not (0 <= box.x1 < box.x2 <= width and 0 <= box.y1 < box.y2 <= height):
            issues.append("box ngoài biên hoặc rỗng")
        if box.y2 - box.y1 < MIN_HEIGHT - HEIGHT_TOLERANCE:
            issues.append("box thấp hơn 16 px")
    return issues


def validate(images, expected, *, near_duplicates=True):
    expected = set(expected)
    errors = {name: ["thiếu ảnh"] for name in sorted(expected - images.keys())}
    errors.update({name: ["ảnh ngoài lô"] for name in sorted(images.keys() - expected)})
    for name in sorted(images.keys() & expected):
        image = images[name]
        issues = []
        if (image.width, image.height) != (WIDTH, HEIGHT):
            issues.append("kích thước ảnh sai")
        seen = set()
        valid_boxes = []
        for index, box in enumerate(image.boxes, start=1):
            problems = box_issues(box)
            issues.extend(f"box {index}: {reason}" for reason in problems)
            signature = box.coords
            if signature in seen:
                issues.append(f"box {index}: box trùng")
            elif near_duplicates and not problems and any(iou(box, other) > DUPLICATE_IOU for other in valid_boxes):
                issues.append(f"box {index}: box gần trùng (IoU > 0,90)")
            seen.add(signature)
            if not problems:
                valid_boxes.append(box)
        if issues:
            errors[name] = issues
    return errors


def yolo_text(image):
    rows = []
    for box in image.boxes:
        x1, y1, x2, y2 = box.coords
        xywh = ((x1 + x2) / (2 * image.width), (y1 + y2) / (2 * image.height),
                (x2 - x1) / image.width, (y2 - y1) / image.height)
        rows.append(f"{CLASS_ID[box.label]} " + " ".join(f"{value:.10g}" for value in xywh))
    return "".join(f"{row}\n" for row in rows)


def iou(left, right):
    width = min(left.x2, right.x2) - max(left.x1, right.x1)
    height = min(left.y2, right.y2) - max(left.y1, right.y1)
    if width <= 0 or height <= 0:
        return 0.0
    intersection = width * height
    left_area = (left.x2 - left.x1) * (left.y2 - left.y1)
    right_area = (right.x2 - right.x1) * (right.y2 - right.y1)
    return intersection / (left_area + right_area - intersection)
