# TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN - ĐHQG-HCM
### KHOA KHOA HỌC DỮ LIỆU & TRÍ TUỆ NHÂN TẠO
---
## HỌC PHẦN: DS200 - PHÂN TÍCH DỮ LIỆU LỚN (BIG DATA ANALYTICS)
### BÁO CÁO BÀI THỰC HÀNH BUỔI 6: PHÂN TÍCH DỮ LIỆU HỌC MÁY

* **Lớp:** DS200.G11.CN2.TTNT
* **Giảng viên hướng dẫn:** ThS. Hà Minh Tân
* **Học viên / Sinh viên thực hiện:** Dương Quốc Thương
* **STT:** 66
* **Email:** hotro.76@gmail.com
* **GitHub Repository:** [https://github.com/barackvn/MayHocNangCao](https://github.com/barackvn/MayHocNangCao)

---

## 📚 DANH SÁCH BÀI THỰC HÀNH

### 1. Lab 3.2: Thuật Toán K-Nearest Neighbors (KNN) & Phương Pháp Elbow
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/Lab3_2_KNN_ThuatToanKLangGiengGanNhat.ipynb)

* **Tập tin notebook:** [Lab3_2_KNN_ThuatToanKLangGiengGanNhat.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/Lab3_2_KNN_ThuatToanKLangGiengGanNhat.ipynb) *(hoặc alias [LAB-3.2.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/LAB-3.2.ipynb))*
* **Tài liệu đề bài & Bài giảng:** `LAB-3.2.pdf` và `HocMay.pdf`
* **Tập dữ liệu thực tế:** [data_cleaned.csv](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/data_cleaned.csv) (Dữ liệu Titanic đã tiền xử lý & One-Hot Encoding: 891 dòng, 25 cột)
* **Nội dung thực hiện chi tiết:**
  - **1.0.1 & 1.0.2 (Load Data):**
    - Đọc dữ liệu `data_cleaned.csv` (891 dòng, 25 cột) với cơ chế tự động tải từ GitHub khi chạy trên Google Colab.
  - **1.0.3 (Segregating Variables):**
    - Phân tách biến độc lập `x` (24 đặc trưng) và biến mục tiêu `y` (`Survived`).
  - **1.0.4 (Scaling & Splitting):**
    - Chuẩn hóa toàn bộ đặc trưng về miền $[0, 1]$ bằng `MinMaxScaler`.
    - Chia tập dữ liệu huấn luyện và kiểm thử bằng `train_test_split(x, y, random_state=56, stratify=y)`.
  - **1.0.5 (Implementing KNN Classifier):**
    - Huấn luyện mô hình KNN ban đầu với `n_neighbors=10`, `metric='euclidean'` và tính `f1_score` (`k_1`).
  - **1.0.6 (Elbow Method for Finding K-Value):**
    - Xây dựng hàm `Elbow(K)` và vẽ đồ thị lỗi kiểm thử trên dải `range(6, 20, 2)` cũng như mở rộng `range(1, 36, 2)` để chọn giá trị tối ưu $K=27$.
    - Huấn luyện lại mô hình với `n_neighbors=27` và so sánh kết quả trước/sau khi dùng phương pháp Elbow (`k_1` vs `k_2`).
  - **Phần Mở rộng (Áp dụng bài giảng `HocMay.pdf`):**
    - Trực quan hóa Ma trận nhầm lẫn (*Confusion Matrix*) trước và sau Elbow.
    - Đánh giá toàn diện qua các độ đo: **Accuracy, Precision, Recall, Specificity, F1-Score, Balanced Accuracy** và thử nghiệm so sánh các độ đo khoảng cách (`euclidean`, `manhattan`, `minkowski`).
