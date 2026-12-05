"""
Chạy suy luận trên ảnh tĩnh (hoặc video) kết hợp 2 mô hình YOLO (không dùng ByteTrack ở giai đoạn test ảnh):
  - Model 1 (2-Stage Smart Crop): yolo11n.pt (person) -> cắt 65% trên + 15% padding -> best_smoking.pt (imgsz=320/416)
  - Model 2 (1-Stage toàn khung hình): best_fire_smoke.pt (imgsz=640)

Ví dụ chạy test bằng hình ảnh:
  python src/infer_demo.py --source test.jpg --smoking-weights weights/best_smoking.pt --fire-weights weights/best_fire_smoke.pt --save out.jpg
"""

import argparse
from pathlib import Path

import cv2
from ultralytics import YOLO

COLOR_MAP = {
    "smoking": (0, 0, 255),      # Đỏ
    "cigarette": (0, 165, 255),  # Cam
    "smoke": (255, 200, 0),      # Xanh dương nhạt
    "fire": (0, 80, 255),        # Đỏ cam
}


def smart_crop_upper_body(frame, box_xyxy, top_ratio=0.65, pad_ratio=0.15):
    h_img, w_img = frame.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in box_xyxy]
    bw, bh = x2 - x1, y2 - y1
    if bw < 30 or bh < 40:
        return None, None

    crop_y1 = max(0, int(y1 - bh * 0.05))
    crop_y2 = min(h_img, int(y1 + bh * top_ratio))
    crop_x1 = max(0, int(x1 - bw * pad_ratio))
    crop_x2 = min(w_img, int(x2 + bw * pad_ratio))

    if crop_x2 <= crop_x1 or crop_y2 <= crop_y1:
        return None, None
    return frame[crop_y1:crop_y2, crop_x1:crop_x2], (crop_x1, crop_y1, crop_x2, crop_y2)


def run_on_frame(frame, person_model, smoking_model, fire_model, conf_thres: float, smoking_imgsz: int):
    alerts = set()

    # 1. Nhánh Hút thuốc (2-Stage Smart Crop)
    if smoking_model is not None and person_model is not None:
        p_results = person_model.predict(frame, classes=[0], conf=0.35, verbose=False)
        crops, offsets = [], []
        for r in p_results:
            for b in r.boxes:
                crop, rect = smart_crop_upper_body(frame, b.xyxy[0].tolist())
                if crop is not None:
                    crops.append(crop)
                    offsets.append(rect)

        if crops:
            smk_results = smoking_model.predict(crops, imgsz=smoking_imgsz, conf=conf_thres, verbose=False)
            for r, (ox1, oy1, ox2, oy2) in zip(smk_results, offsets):
                # Vẽ khung người đã crop mờ để dễ quan sát
                cv2.rectangle(frame, (ox1, oy1), (ox2, oy2), (120, 120, 120), 1)
                names = r.names
                for b in r.boxes:
                    conf = float(b.conf[0])
                    if conf < conf_thres:
                        continue
                    cls_name = str(names[int(b.cls[0])])
                    bx1, by1, bx2, by2 = [int(v) for v in b.xyxy[0].tolist()]
                    gx1, gy1, gx2, gy2 = ox1 + bx1, oy1 + by1, ox1 + bx2, oy1 + by2
                    color = COLOR_MAP.get(cls_name.lower(), (0, 255, 0))
                    cv2.rectangle(frame, (gx1, gy1), (gx2, gy2), color, 2)
                    cv2.putText(frame, f"{cls_name} {conf:.2f}", (gx1, max(20, gy1 - 8)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    alerts.add(cls_name.upper())

    # 2. Nhánh Khói & Lửa (1-Stage toàn khung hình)
    if fire_model is not None:
        f_results = fire_model.predict(frame, imgsz=640, conf=conf_thres, verbose=False)
        for r in f_results:
            names = r.names
            for b in r.boxes:
                conf = float(b.conf[0])
                if conf < conf_thres:
                    continue
                cls_name = str(names[int(b.cls[0])])
                x1, y1, x2, y2 = [int(v) for v in b.xyxy[0].tolist()]
                color = COLOR_MAP.get(cls_name.lower(), (0, 255, 0))
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, f"{cls_name} {conf:.2f}", (x1, max(20, y1 - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                alerts.add(cls_name.upper())

    if alerts:
        cv2.putText(frame, f"ALERT: {', '.join(sorted(alerts))}", (15, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)
    return frame, alerts


def main():
    parser = argparse.ArgumentParser(description="Test 2-Stage Smart Crop (Smoking) + 1-Stage (Fire/Smoke)")
    parser.add_argument("--source", required=True, help="Đường dẫn ảnh (hoặc thư mục ảnh / video)")
    parser.add_argument("--person-weights", default="yolo11n.pt", help="Model Stage 1 detect người")
    parser.add_argument("--smoking-weights", default="weights/best_smoking.pt", help="Model 1 (Hút thuốc)")
    parser.add_argument("--fire-weights", default="weights/best_fire_smoke.pt", help="Model 2 (Khói & Lửa)")
    parser.add_argument("--smoking-imgsz", type=int, default=320, help="Kích thước ảnh crop cho Model Smoking")
    parser.add_argument("--conf", type=float, default=0.35, help="Ngưỡng tin cậy")
    parser.add_argument("--save", default=None, help="Đường dẫn lưu ảnh/video kết quả")
    args = parser.parse_args()

    smoking_model = YOLO(args.smoking_weights) if Path(args.smoking_weights).exists() else None
    fire_model = YOLO(args.fire_weights) if Path(args.fire_weights).exists() else None
    person_model = YOLO(args.person_weights) if smoking_model is not None else None

    if smoking_model is None and fire_model is None:
        raise FileNotFoundError("Không tìm thấy trọng số best_smoking.pt hoặc best_fire_smoke.pt.")

    src_path = Path(args.source)
    img_exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

    if src_path.is_file() and src_path.suffix.lower() in img_exts:
        frame = cv2.imread(str(src_path))
        frame, alerts = run_on_frame(frame, person_model, smoking_model, fire_model, args.conf, args.smoking_imgsz)
        print("Phát hiện:", sorted(alerts) if alerts else "Không phát hiện vi phạm")
        if args.save:
            cv2.imwrite(args.save, frame)
            print(f"Đã lưu kết quả tại: {args.save}")
        else:
            cv2.imshow("Smoking (2-Stage) & Fire/Smoke Detection", frame)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        return

    cap = cv2.VideoCapture(int(args.source) if args.source.isdigit() else str(src_path))
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được nguồn: {args.source}")

    writer = None
    if args.save:
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        writer = cv2.VideoWriter(args.save, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        frame, _ = run_on_frame(frame, person_model, smoking_model, fire_model, args.conf, args.smoking_imgsz)
        if writer:
            writer.write(frame)
        cv2.imshow("Smoking (2-Stage) & Fire/Smoke Detection (Q to quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
