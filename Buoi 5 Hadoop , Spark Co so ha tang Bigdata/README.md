# TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN - ĐHQG-HCM
### KHOA KHOA HỌC DỮ LIỆU & TRÍ TUỆ NHÂN TẠO
---
## HỌC PHẦN: DS200 - PHÂN TÍCH DỮ LIỆU LỚN (BIG DATA ANALYTICS)
### BÁO CÁO BÀI THỰC HÀNH BUỔI 5: HADOOP, SPARK & CƠ SỞ HẠ TẦNG BIG DATA

* **Lớp:** DS200.G11.CN2.TTNT
* **Giảng viên hướng dẫn:** ThS. Hà Minh Tân
* **Học viên / Sinh viên thực hiện:** Dương Quốc Thương
* **STT:** 66
* **Email:** hotro.76@gmail.com
* **GitHub Repository:** [https://github.com/barackvn/MayHocNangCao](https://github.com/barackvn/MayHocNangCao)

---

## 📚 DANH SÁCH BÀI THỰC HÀNH

### 1. Lab 6: Dự Đoán Đánh Giá Của Khách Hàng Bằng Thuật Toán Linear Regression Trên PySpark
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/barackvn/MayHocNangCao/blob/main/Buoi%205%20Hadoop%20,%20Spark%20Co%20so%20ha%20tang%20Bigdata/Lab6_PySpark_LinearRegression_ShoppingTrends.ipynb)

* **Tập tin notebook:** [Lab6_PySpark_LinearRegression_ShoppingTrends.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi%205%20Hadoop%20,%20Spark%20Co%20so%20ha%20tang%20Bigdata/Lab6_PySpark_LinearRegression_ShoppingTrends.ipynb) *(hoặc alias [sourcecode.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi%205%20Hadoop%20,%20Spark%20Co%20so%20ha%20tang%20Bigdata/sourcecode.ipynb))*
* **Tài liệu đề bài:** `sourcecode.pdf`
* **Tập dữ liệu thực tế:** [shopping_trends.csv](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi%205%20Hadoop%20,%20Spark%20Co%20so%20ha%20tang%20Bigdata/shopping_trends.csv) *(và file gốc `shopping_trends (1).csv` - 3,900 bản ghi giao dịch mua sắm, 19 thuộc tính)*
* **Nội dung thực hiện chi tiết:**
  - **Bước 1 (Cài đặt & Chuẩn bị dữ liệu):**
    - Hỗ trợ tự động cài đặt `pyspark` và tự động tải `shopping_trends.csv` từ GitHub khi chạy trên Google Colab.
    - Khởi tạo `SparkSession` với ứng dụng `CustomerShoppingRating` và nạp dữ liệu từ file CSV với `inferSchema=True`.
  - **Bước 2 (Tiền xử lý dữ liệu - Preprocessing Data):**
    - Kiểm tra dữ liệu bị thiếu phân biệt theo kiểu dữ liệu (`NumericType` kiểm tra `isNull() | isnan()`, kiểu chuỗi chỉ kiểm tra `isNull()`).
    - Mã hóa cột `Frequency of Purchases` thành `FrequencyEncoded` (`Weekly=4`, `Fortnightly=3`, `Monthly=2`, `Annually=1`, `otherwise=0`).
    - Áp dụng `StringIndexer` cho 7 thuộc tính phân loại (`Gender`, `Season`, `Subscription Status`, `Payment Method`, `Shipping Type`, `Discount Applied`, `Promo Code Used`) và kiểm tra loại bỏ các cột chỉ chứa 1 giá trị duy nhất.
  - **Bước 3 (Phân tích tương quan & Chọn đặc trưng - Feature Selection):**
    - Loại bỏ cột định danh `Customer ID`, cột mục tiêu `Review Rating` và cột phụ thuộc tuyến tính `Promo Code UsedIndex`.
    - Tính toán hệ số tương quan với `Review Rating`, trực quan hóa bằng biểu đồ cột ngang (*Feature Importance for Review Rating*).
    - Giữ lại **Top 5 đặc trưng** quan trọng nhất (`Purchase Amount (USD)`, `SeasonIndex`, `Age`, `FrequencyEncoded`, `Discount AppliedIndex`) tạo thành DataFrame `df_important`.
  - **Bước 4 (Linear Regression trên PySpark RDD - MapReduce Normal Equation):**
    - Chuyển DataFrame sang RDD (`df_important.rdd`).
    - Tính toán song song $X^T X$ và $X^T y$ thông qua các phép biến đổi `map` (`np.outer`) và `reduce`.
    - Giải phương trình chuẩn $\beta = (X^T X)^{-1} X^T y$, dự đoán trên RDD và giới hạn trần điểm tối đa 5.0.
    - Trực quan hóa bằng biểu đồ cột so sánh và biểu đồ phân phối Histogram, tính toán các chỉ số sai số `MAE` và `RMSE`.
  - **Bước 5 (So sánh với Generalized Linear Regression - PySpark MLlib):**
    - Sử dụng `VectorAssembler` tạo vector đặc trưng `features`.
    - Chia dữ liệu thành tập Train (80%) và Test (20%) với `seed=42`.
    - Huấn luyện mô hình `GeneralizedLinearRegression(family="gaussian", link="identity")`.
    - Vẽ biểu đồ cột so sánh giá trị thực tế và giá trị dự đoán trên tập kiểm tra, đánh giá bằng `RegressionEvaluator` (`RMSE`, `MAE`) và lập bảng so sánh hai mô hình.
