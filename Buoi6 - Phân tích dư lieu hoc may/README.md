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

### 1. Lab 3.2: Thuật toán KNN (K-Nearest Neighbors)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/Lab3_2_KNN_ThuatToanKLangGiengGanNhat.ipynb)

* **Tập tin notebook:** [Lab3_2_KNN_ThuatToanKLangGiengGanNhat.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/Lab3_2_KNN_ThuatToanKLangGiengGanNhat.ipynb) *(hoặc [LAB-3.2.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/LAB-3.2.ipynb))*
* **Tài liệu đề bài:** `LAB-3.2.pdf`
* **Tập dữ liệu:** [data_cleaned.csv](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/data_cleaned.csv) (891 dòng, 25 cột)
* **Nội dung thực hiện theo đúng `LAB-3.2.pdf`:**
  - **1.0.1 Importing Libraries:** Nhập các thư viện `pandas`, `numpy`, `matplotlib.pyplot`, `warnings`.
  - **1.0.2 Load the data:** Đọc file `data_cleaned.csv` (891, 25) và xem 5 dòng đầu (`data.head()`).
  - **1.0.3 Segregating variables:** Tách biến độc lập `x` và biến phụ thuộc `y` (`Survived`).
  - **1.0.4 Scaling the data:** Chuẩn hóa dữ liệu bằng `MinMaxScaler` và chia tập Train/Test với `train_test_split(x, y, random_state=56, stratify=y)`.
  - **1.0.5 Implementing KNN Classifier:** Khởi tạo và huấn luyện `KNeighborsClassifier(n_neighbors=10, metric='euclidean')`, tính `f1_score` (`k_1`).
  - **1.0.6 Elbow for Finding K-Value:** Xây dựng hàm `Elbow(K)`, vẽ biểu đồ `Elbow Curve for test` trên `range(6, 20, 2)`, chọn `K=27`, huấn luyện lại mô hình và so sánh `k_1` với `k_2` cùng đầy đủ giải thích của giảng viên.

---

### 2. Lab 3.3: Cross Validation - Xác thực chéo
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/Lab3_3_CrossValidation_XacThucCheo.ipynb)

* **Tập tin notebook:** [Lab3_3_CrossValidation_XacThucCheo.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/Lab3_3_CrossValidation_XacThucCheo.ipynb) *(hoặc [LAB-3.3.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi6%20-%20Ph%C3%A2n%20t%C3%ADch%20d%C6%B0%20lieu%20hoc%20may/LAB-3.3.ipynb))*
* **Tài liệu đề bài:** `LAB-3.3.pdf`
* **Tập dữ liệu:** `load_breast_cancer()` từ `sklearn.datasets` (569 dòng, 30 đặc trưng + cột `target`).
* **Nội dung thực hiện theo đúng `LAB-3.3.pdf`:**
  - **1 & 1.1 Lý thuyết:** Định nghĩa Cross Validation (3 bước thực hiện) và Stratified K-Fold Cross Validation (nguyên lý lấy mẫu phân tầng cho dữ liệu mất cân bằng) bằng cả tiếng Việt và tiếng Anh như trong tài liệu.
  - **Nạp dữ liệu:** Tải bộ dữ liệu ung thư vú `load_breast_cancer()` và tách `X`, `y`.
  - **1.2 Use manual `train_test_split`:** Chia thủ công tỷ lệ `test_size=0.2`, huấn luyện `LogisticRegression()` và xuất ma trận nhầm lẫn `confusion_matrix`.
  - **1.3 Use `StratifiedKFold`:** Chia 5-fold phân tầng (`n_splits=5, shuffle=True, random_state=45`), huấn luyện `LogisticRegression(C=2)` qua từng fold, tính `roc_auc_score`, in ma trận nhầm lẫn và tính trung bình điểm CV (`Mean cv Score`).
