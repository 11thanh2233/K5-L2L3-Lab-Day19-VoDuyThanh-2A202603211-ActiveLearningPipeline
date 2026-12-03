# Nguồn ảnh

Ảnh gốc thuộc [Udacity Annotated Driving Dataset](https://github.com/udacity/self-driving-car/blob/master/annotations/README.md). Udacity công bố dataset theo MIT trong [giấy phép nguồn](https://github.com/udacity/self-driving-car/blob/master/LICENSE.md) và ghi mục đích giáo dục. Giữ thông báo bản quyền tại [LICENSE-UDACITY.txt](LICENSE-UDACITY.txt).

Bài lab dùng 288 ảnh trích từ một bản Kaggle đã resize về 480 × 300. Bản lab đã đổi ID, bỏ metadata và làm mờ các vùng biển số đọc được trong lượt rà tự động. Bản Kaggle cụ thể và người tải lên chưa được xác minh. Người phụ trách cần xác nhận nguồn của bản trích trước khi phát hành bài lab.

- `data/test/images/`: 30 ảnh từ R04, R05 và R06 để đánh giá. Giữ ngoài tập train.
- `data/pool/images/`: 258 ảnh từ bảy đoạn còn lại để chọn và gán nhãn train.
