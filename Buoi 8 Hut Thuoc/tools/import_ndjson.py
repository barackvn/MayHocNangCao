"""
Chuyển đổi file .ndjson tải từ Ultralytics Platform (vd: smoking-v1.ndjson)
thành dataset YOLO chuẩn (train / dev / test) với mapping class thống nhất:
  0: smoking
  1: cigarette
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
import yaml

SPLIT_MAP = {
    "train": "train",
    "val": "dev",
    "dev": "dev",
    "test": "test",
}

# smoking-v1.ndjson có {"0": "cigarette", "1": "smoking"} -> chuẩn hóa về {0: smoking, 1: cigarette}
CLASS_REMAP_BY_NAME = {
    "smoking": 0,
    "smoker": 0,
    "cigarette": 1,
}


def download_one(item: dict, out_dir: Path, src_names: dict[int, str], min_box_size: float) -> tuple[str, bool, str]:
    split = SPLIT_MAP.get(str(item.get("split", "train")).lower(), "train")
    fname = Path(item["file"]).name
    stem = Path(fname).stem
    img_path = out_dir / "images" / split / fname
    lbl_path = out_dir / "labels" / split / f"{stem}.txt"

    img_path.parent.mkdir(parents=True, exist_ok=True)
    lbl_path.parent.mkdir(parents=True, exist_ok=True)

    # Tải ảnh nếu chưa tồn tại hoặc rỗng
    if not img_path.exists() or img_path.stat().st_size == 0:
        try:
            resp = requests.get(item["url"], timeout=25)
            resp.raise_for_status()
            img_path.write_bytes(resp.content)
        except Exception as exc:
            return split, False, f"{fname}: {exc}"

    # Ghi file nhãn YOLO đã chuẩn hóa class ID và lọc box quá nhỏ
    boxes = (item.get("annotations") or {}).get("boxes") or []
    lines = []
    for box in boxes:
        if len(box) < 5:
            continue
        raw_cls = int(box[0])
        xc, yc, w, h = float(box[1]), float(box[2]), float(box[3]), float(box[4])
        if w < min_box_size or h < min_box_size:
            continue
        cls_name = src_names.get(raw_cls, "").lower()
        new_cls = CLASS_REMAP_BY_NAME.get(cls_name, raw_cls)
        lines.append(f"{new_cls} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}")

    lbl_path.write_text("\n".join(lines), encoding="utf-8")
    return split, True, fname


def main():
    parser = argparse.ArgumentParser(description="Import Ultralytics .ndjson dataset")
    parser.add_argument("--ndjson", required=True, help="Đường dẫn file .ndjson")
    parser.add_argument("--out-dir", required=True, help="Thư mục dataset YOLO đầu ra")
    parser.add_argument("--workers", type=int, default=16, help="Số luồng tải ảnh song song")
    parser.add_argument("--min-box-size", type=float, default=0.008, help="Lọc box nhỏ hơn ngưỡng chuẩn hóa")
    args = parser.parse_args()

    ndjson_path = Path(args.ndjson)
    out_dir = Path(args.out_dir)

    src_names: dict[int, str] = {}
    items = []
    with ndjson_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("type") == "dataset":
                raw_names = obj.get("class_names") or {}
                src_names = {int(k): str(v) for k, v in raw_names.items()}
            elif obj.get("type") == "image":
                items.append(obj)

    print(f"Found {len(items)} images in {ndjson_path.name} | source classes={src_names}")

    # Xóa sạch dataset cũ ở out_dir (trừ data.yaml sẽ ghi lại) để tránh lẫn ảnh cũ
    for sub in ("images", "labels"):
        for sp in ("train", "dev", "test"):
            d = out_dir / sub / sp
            if d.exists():
                for old in d.glob("*"):
                    if old.is_file():
                        old.unlink()

    counts = {"train": 0, "dev": 0, "test": 0}
    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(download_one, it, out_dir, src_names, args.min_box_size) for it in items]
        for idx, fut in enumerate(as_completed(futures), 1):
            split, ok, info = fut.result()
            if ok:
                counts[split] += 1
            else:
                failed.append(info)
            if idx % 300 == 0 or idx == len(items):
                print(f"Progress: {idx}/{len(items)} | counts={counts} | failed={len(failed)}")

    cfg = {
        "path": str(out_dir.resolve()),
        "train": "images/train",
        "val": "images/dev",
        "test": "images/test",
        "names": {0: "smoking", 1: "cigarette"},
    }
    (out_dir / "data.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"DONE! Saved to {out_dir} | counts={counts} | failed={len(failed)}")
    if failed:
        print("Sample failures:", failed[:5])


if __name__ == "__main__":
    main()
