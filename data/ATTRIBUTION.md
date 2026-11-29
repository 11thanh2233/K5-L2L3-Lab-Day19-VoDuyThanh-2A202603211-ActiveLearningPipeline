# Nguồn ảnh

Ảnh gốc thuộc bộ Udacity annotated driving dataset. Tài liệu upstream ghi nhận các bộ nhãn của CrowdAI và Autti. Xem `annotations/README.md` và `LICENSE.md` trong kho `udacity/self-driving-car`. Thông báo MIT có trong [LICENSE-UDACITY.txt](LICENSE-UDACITY.txt).

Bài thực hành trích một phần từ bản Kaggle đã resize. Người tải bản đó lên chưa được xác minh. Ảnh giữ kích thước 480 × 300, đổi ID và bỏ metadata. Các vùng có biển số đọc được trong lượt rà tự động đã được làm mờ. Nguồn công khai vẫn có thể được đối chiếu theo hình ảnh.

Các mốc `t_s` trong `frames.csv` cách nhau theo bội số của 0,25 giây. Trong mỗi đoạn ghi hình, các mốc này giữ thứ tự ảnh và kết quả so sánh khoảng cách với ngưỡng 3 giây.

Dùng dữ liệu để thực hành trên lớp. Tài liệu upstream lưu ý dữ liệu và nhãn có thể thiếu. Nhãn gợi ý test và seed được tạo bằng YOLO26n với weights COCO. Duyệt ảnh và sửa bounding box trước khi dùng nhãn.
