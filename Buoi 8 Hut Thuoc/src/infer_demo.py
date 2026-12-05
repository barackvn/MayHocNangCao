"""
Chạy suy luận kết hợp 2 mô hình YOLO:
  - Model 1: Phát hiện hành vi hút thuốc (smoking, cigarette)
  - Model 2: Phát hiện khói & lửa (smoke, fire)

Ví dụ chạy:
  python src/infer_demo.py --source 0 --smoking-weights weights/best_smoking.pt --fire-weights weights/best_fire_smoke.pt
  python src/infer_demo.py --source test_video.mp4 --save output.mp4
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


def draw_detections(frame, results, conf_thres: float):
    alerts = set()
    for r in results:
        names = r.names
        for b in r.boxes:
            conf = float(b.conf[0])
            if conf < conf_thres:
                continue
            cls_name = str(names[int(b.cls[0])])
            x1, y1, x2, y2 = [int(v) for v in b.xyxy[0].tolist()]
            color = COLOR_MAP.get(cls_name.lower(), (0, 255, 0))
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            label = f"{cls_name} {conf:.2f}"
            cv2.putText(frame, label, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            alerts.add(cls_name.upper())
    return alerts


def main():
    parser = argparse.ArgumentParser(description="Demo kết hợp 2 model: Hút thuốc + Khói & Lửa")
    parser.add_argument("--source", default="0", help="Đường dẫn ảnh/video hoặc 0 cho webcam")
    parser.add_argument("--smoking-weights", default="weights/best_smoking.pt", help="Trọng số Model 1 (Hút thuốc)")
    parser.add_argument("--fire-weights", default="weights/best_fire_smoke.pt", help="Trọng số Model 2 (Khói & Lửa)")
    parser.add_argument("--conf", type=float, default=0.35, help="Ngưỡng tin cậy")
    parser.add_argument("--save", default=None, help="Đường dẫn lưu ảnh/video kết quả")
    args = parser.parse_args()

    models = []
    if Path(args.smoking_weights).exists():
        models.append(("Smoking", YOLO(args.smoking_weights)))
        print(f"Đã nạp Model 1 (Smoking): {args.smoking_weights}")
    if Path(args.fire_weights).exists():
        models.append(("FireSmoke", YOLO(args.fire_weights)))
        print(f"Đã nạp Model 2 (Fire & Smoke): {args.fire_weights}")

    if not models:
        raise FileNotFoundError(
            "Không tìm thấy file trọng số .pt nào. Hãy huấn luyện trên Colab và đặt vào thư mục weights/."
        )

    src = int(args.source) if args.source.isdigit() else args.source
    img_exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

    if isinstance(src, str) and Path(src).suffix.lower() in img_exts:
        frame = cv2.imread(src)
        alerts = set()
        for _, m in models:
            alerts |= draw_detections(frame, m.predict(frame, conf=args.conf, verbose=False), args.conf)
        if alerts:
            cv2.putText(frame, f"ALERT: {', '.join(sorted(alerts))}", (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)
        if args.save:
            cv2.imwrite(args.save, frame)
            print(f"Đã lưu kết quả tại: {args.save}")
        else:
            cv2.imshow("Smoking & Fire/Smoke Detection", frame)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        return

    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được nguồn video: {args.source}")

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
        alerts = set()
        for _, m in models:
            alerts |= draw_detections(frame, m.predict(frame, conf=args.conf, verbose=False), args.conf)

        if alerts:
            cv2.putText(frame, f"ALERT: {', '.join(sorted(alerts))}", (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)

        if writer:
            writer.write(frame)
        cv2.imshow("Smoking & Fire/Smoke Detection (Q to quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
