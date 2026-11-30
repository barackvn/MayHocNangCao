# TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN - ĐHQG-HCM
### KHOA KHOA HỌC DỮ LIỆU & TRÍ TUỆ NHÂN TẠO
---
## HỌC PHẦN: DS200 - PHÂN TÍCH DỮ LIỆU LỚN (BIG DATA ANALYTICS)
### BÁO CÁO BÀI THỰC HÀNH BUỔI 7: CÁC THƯ VIỆN HỌC MÁY CHO DỮ LIỆU (PHÂN CỤM)

* **Lớp:** DS200.G11.CN2.TTNT
* **Giảng viên hướng dẫn:** ThS. Hà Minh Tân
* **Học viên / Sinh viên thực hiện:** Dương Quốc Thương
* **STT / MSSV:** 66
* **Email:** hotro.76@gmail.com
* **GitHub Repository:** [https://github.com/barackvn/MayHocNangCao](https://github.com/barackvn/MayHocNangCao)

---

## 📚 DANH SÁCH BÀI THỰC HÀNH

### 1. Thực hành 2 (TH2): Hệ thống Học máy với Bài toán Phân cụm (K-Means, GMM, DBSCAN)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/barackvn/MayHocNangCao/blob/main/Buoi7-Cac%20Thu%20Vien%20h%E1%BB%8Dc%20m%C3%A1y%20cho%20d%E1%BB%AF%20li%E1%BB%87u/TH2_DuongQuocThuong_66.ipynb)

* **Tập tin notebook:** [TH2_DuongQuocThuong_66.ipynb](https://github.com/barackvn/MayHocNangCao/blob/main/Buoi7-Cac%20Thu%20Vien%20h%E1%BB%8Dc%20m%C3%A1y%20cho%20d%E1%BB%AF%20li%E1%BB%87u/TH2_DuongQuocThuong_66.ipynb)
* **Tài liệu đề bài:** `ML.pdf`
* **Tập dữ liệu:** `load_wine(as_frame=True)` có sẵn trong `scikit-learn` (178 mẫu rượu, 13 đặc trưng hóa học, 3 nhãn thực tế dùng đối chiếu).
* **Nội dung thực hiện theo đúng `ML.pdf`:**
  - **Phần A - Khám phá dữ liệu Wine (EDA & Scaling):** Kiểm tra cấu trúc `(178, 14)`, giá trị thiếu (`0`), vẽ biểu đồ phân bố 4 đặc trưng & ma trận tương quan, chuẩn hóa dữ liệu bằng `StandardScaler`.
  - **Phần B - Phân cụm bằng K-Means:** Khảo sát `K_range = range(2, 11)` bằng Elbow Method & Silhouette Score để chọn `k = 3`; huấn luyện K-Means, trực quan hóa PCA 2D với centroids và đánh giá (`Silhouette = 0.285`, `Davies-Bouldin = 1.389`, `ARI = 0.897`, `NMI = 0.876`).
  - **Phần C - Phân cụm bằng Gaussian Mixture Model (GMM):** Huấn luyện GMM với `n_components=3, covariance_type='full'`, trực quan hóa PCA 2D và so sánh 5 chỉ số với K-Means.
  - **Phần D - Phân cụm bằng DBSCAN:** Thử nghiệm dải `eps` (mở rộng đến `3.0`), chọn `eps = 2.2` (`2` cụm, `55` điểm nhiễu, `Silhouette = 0.143`) và trực quan hóa PCA 2D.
  - **Phần E - So sánh tổng hợp & Báo cáo ngắn:** Lập bảng so sánh 3 phương pháp, nhận xét chi tiết từng phần và hoàn thiện khung báo cáo ngắn theo quy trình nộp bài.
