# frames là một từ điển có tên ảnh làm khóa. Mỗi giá trị có thuộc tính
# .recording chứa mã đoạn ghi hình. recordings là một từ điển có vai trò
# làm khóa và một bộ mã đoạn ghi hình làm giá trị. Ảnh có mã thuộc nhóm
# nào thì nhận vai trò của nhóm đó. Các ảnh còn lại thuộc pool.

# Trong ví dụ này, a.jpg thuộc đoạn X và b.jpg thuộc đoạn Y. Nếu recordings là
# {"test": ("X",)}, hàm trả về {"a.jpg": "test", "b.jpg": "pool"}.


def assign_roles(frames, recordings):
    # TODO(học viên). Trả về một từ điển có tên ảnh làm khóa và vai trò làm giá trị.
    return None
