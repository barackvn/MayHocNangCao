# TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN - ĐHQG-HCM
### KHOA KHOA HỌC DỮ LIỆU & TRÍ TUỆ NHÂN TẠO
---
## HỌC PHẦN: DS200 - PHÂN TÍCH DỮ LIỆU LỚN (BIG DATA ANALYTICS)
### BUỔI 8: HỆ THỐNG PHÁT HIỆN HÀNH VI HÚT THUỐC, KHÓI VÀ LỬA (KIẾN TRÚC 2 MODEL TÁCH RIÊNG)

* **Sinh viên thực hiện:** Dương Quốc Thương — **MSSV:** 26410127 (STT: 66)
* **Lớp:** DS200.G11.CN2.TTNT
* **Giảng viên hướng dẫn:** ThS. Hà Minh Tân
* **GitHub Repository:** [https://github.com/barackvn/MayHocNangCao](https://github.com/barackvn/MayHocNangCao)

---

## 1. Kiến trúc 2 Dataset & 2 Model Tách riêng

Hệ thống tách làm **2 bài toán độc lập** để tránh xung đột nhãn chéo và tối ưu chất lượng gán nhãn:
1. **Model 1 — Phát hiện Hút thuốc (`dataset_smoking`):**
   * `0: smoking` — Hành vi người đang hút thuốc (đưa điếu thuốc/vape lên miệng).
   * `1: cigarette` — Điếu thuốc lá / vape.
2. **Model 2 — Phát hiện Khói & Lửa (`dataset_fire_smoke`):**
   * `0: smoke` — Đám khói (khói cháy hoặc khói thuốc mỏng).
   * `1: fire` — Ngọn lửa / đầu bật lửa / tia lửa.

Mỗi dataset được chia chuẩn **3 tập `train / dev / test` (70% / 15% / 15%)** có phân tầng theo lớp (*stratified*), với file `data.yaml`:
* `train: images/train` (huấn luyện)
* `val: images/dev` (chọn checkpoint tối ưu)
* `test: images/test` (đánh giá khách quan cuối cùng)

---

## 2. Cấu trúc Thư mục

```text
Buoi 8 Hut Thuoc/
├── README.md
├── requirements.txt
├── data/
│   ├── raw_smoking/                           # Ảnh thu thập thô cho bài toán Hút thuốc
│   ├── raw_fire_smoke/                        # Ảnh thu thập / tải về cho bài toán Khói & Lửa
│   ├── dataset_smoking/                       # Dataset 1 chuẩn YOLO (train/dev/test)
│   └── dataset_fire_smoke/                    # Dataset 2 chuẩn YOLO (train/dev/test)
├── tools/
│   ├── collect_data.py                        # Thu thập dữ liệu (HuggingFace, GitHub, Crawl ảnh, Cắt video)
│   └── labeler_web/
│       ├── app.py                             # Backend Web Gán nhãn (FastAPI)
│       └── static/index.html                  # Giao diện gán nhãn (Canvas + Phím tắt + Auto-Prelabel)
├── notebooks/
│   └── Train_FineTune_2Models_Colab.ipynb     # Notebook Fine-tune 2 model trên Google Colab GPU
└── src/
    └── infer_demo.py                          # Chạy suy luận kết hợp 2 model (ảnh / video / webcam)
```

---

## 3. Hướng dẫn Sử dụng Nhanh

### Bước 1: Cài đặt thư viện
```bash
pip install -r requirements.txt
```

### Bước 2: Thu thập dữ liệu (`tools/collect_data.py`)
```bash
# 1. Tải dataset Khói & Lửa từ Hugging Face (Hajorda/flameye-wildfire-detection)
python tools/collect_data.py hf-fire --limit 400

# 2. Tải dữ liệu hút thuốc / thuốc lá từ GitHub (luthfajr/driver-inattention-detection)
python tools/collect_data.py gh-smoking

# 3. Crawl thêm ảnh thực tế theo từ khóa từ Bing (lưu vào raw_smoking hoặc raw_fire_smoke)
python tools/collect_data.py crawl --project smoking --query "person smoking cigarette cctv" --limit 100
python tools/collect_data.py crawl --project fire_smoke --query "cigarette smoke indoor" --limit 80

# 4. Cắt khung hình từ video tự quay
python tools/collect_data.py video --project smoking --source path/to/video.mp4 --every 15
```

### Bước 3: Mở Trang Web Gán nhãn lại & Chia `train / dev / test`
```bash
python tools/labeler_web/app.py
```
Mở trình duyệt tại **[http://localhost:8000](http://localhost:8000)**:
* Chuyển đổi qua lại giữa 2 dự án: **Hút thuốc (`smoking`, `cigarette`)** và **Khói & Lửa (`smoke`, `fire`)**.
* Dùng phím `1`, `2` chọn nhãn; kéo chuột vẽ hộp; `A`/`D` chuyển ảnh; `S` lưu; `Delete` xóa hộp.
* Bấm **Auto-Label** để AI gợi ý sẵn khung hình (giúp gán nhãn lại cực nhanh).
* Bấm **Export Train/Dev/Test (70/15/15)** để tự động chia 3 tập và tạo `data.yaml`.

### Bước 4: Fine-tune 2 Model trên Google Colab
Mở notebook trên Colab:
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/barackvn/MayHocNangCao/blob/main/Buoi%208%20Hut%20Thuoc/notebooks/Train_FineTune_2Models_Colab.ipynb)

### Bước 5: Chạy Demo kết hợp 2 Model (`src/infer_demo.py`)
```bash
# Chạy trên ảnh, video hoặc webcam (source=0)
python src/infer_demo.py --source 0 --smoking-weights weights/best_smoking.pt --fire-weights weights/best_fire_smoke.pt
```
