"""
Chuyển đổi một hoặc nhiều file .ndjson tải từ Ultralytics Platform
thành dataset YOLO chuẩn (train / dev / test).

Hỗ trợ 2 chế độ:
  - Mặc định (2 class): 0: smoking, 1: cigarette
  - --cigarette-only (1 class): 0: cigarette (lọc sạch các box khác)
"""

import argparse
import json
import random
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

CIGARETTE_NAMES = {"cigarette", "香烟"}
SMOKING_NAMES = {"smoking", "smoker", "吸烟人员"}


def remap_boxes(boxes, src_names: dict[int, str], min_box_size: float, cigarette_only: bool) -> list[str]:
    lines = []
    for box in boxes or []:
        if len(box) < 5:
            continue
        raw_cls = int(box[0])
        xc, yc, w, h = float(box[1]), float(box[2]), float(box[3]), float(box[4])
        if w < min_box_size or h < min_box_size:
            continue
        cls_name = src_names.get(raw_cls, "").strip().lower()

        if cigarette_only:
            if cls_name not in CIGARETTE_NAMES:
                continue
            new_cls = 0
        else:
            if cls_name in SMOKING_NAMES:
                new_cls = 0
            elif cls_name in CIGARETTE_NAMES:
                new_cls = 1
            else:
                continue

        lines.append(f"{new_cls} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}")
    return lines


def load_ndjson_items(
    ndjson_path: Path,
    min_box_size: float,
    cigarette_only: bool,
    max_per_source: int,
    keep_empty: bool,
    seed: int,
) -> tuple[list[dict], dict[int, str]]:
    src_names: dict[int, str] = {}
    by_split: dict[str, list[dict]] = {"train": [], "dev": [], "test": []}
    prefix = ndjson_path.stem.replace(" ", "_")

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
                boxes = (obj.get("annotations") or {}).get("boxes") or []
                lines = remap_boxes(boxes, src_names, min_box_size, cigarette_only)
                if not lines and not keep_empty:
                    continue
                split = SPLIT_MAP.get(str(obj.get("split", "train")).lower(), "train")
                by_split[split].append({
                    "prefix": prefix,
                    "file": obj["file"],
                    "url": obj["url"],
                    "split": split,
                    "label_lines": lines,
                })

    rng = random.Random(seed)
    selected = []
    total_avail = sum(len(v) for v in by_split.values())
    if max_per_source > 0 and total_avail > max_per_source:
        ratios = {"train": 0.70, "dev": 0.15, "test": 0.15}
        for sp, items in by_split.items():
            rng.shuffle(items)
            cap = max(1, int(max_per_source * ratios[sp])) if items else 0
            selected.extend(items[:cap])
    else:
        for items in by_split.values():
            selected.extend(items)

    return selected, src_names


def download_one(item: dict, out_dir: Path) -> tuple[str, bool, str]:
    split = item["split"]
    orig_name = Path(item["file"]).name
    fname = f"{item['prefix']}__{orig_name}"
    stem = Path(fname).stem
    img_path = out_dir / "images" / split / fname
    lbl_path = out_dir / "labels" / split / f"{stem}.txt"

    img_path.parent.mkdir(parents=True, exist_ok=True)
    lbl_path.parent.mkdir(parents=True, exist_ok=True)

    if not img_path.exists() or img_path.stat().st_size == 0:
        try:
            resp = requests.get(item["url"], timeout=25)
            resp.raise_for_status()
            img_path.write_bytes(resp.content)
        except Exception as exc:
            return split, False, f"{fname}: {exc}"

    lbl_path.write_text("\n".join(item["label_lines"]), encoding="utf-8")
    return split, True, fname


def main():
    parser = argparse.ArgumentParser(description="Import one or more Ultralytics .ndjson datasets")
    parser.add_argument("--ndjson", nargs="*", default=[], help="Đường dẫn một hoặc nhiều file .ndjson")
    parser.add_argument("--ndjson-dir", default=None, help="Thư mục chứa các file .ndjson")
    parser.add_argument("--out-dir", required=True, help="Thư mục dataset YOLO đầu ra")
    parser.add_argument("--workers", type=int, default=20, help="Số luồng tải ảnh song song")
    parser.add_argument("--min-box-size", type=float, default=0.008, help="Lọc box nhỏ hơn ngưỡng chuẩn hóa")
    parser.add_argument("--cigarette-only", action="store_true", help="Chỉ giữ 1 class duy nhất 0: cigarette")
    parser.add_argument("--max-per-source", type=int, default=0, help="Giới hạn tối đa ảnh mỗi file .ndjson (0 = lấy hết)")
    parser.add_argument("--keep-empty", action="store_true", help="Giữ lại ảnh không có box làm background")
    parser.add_argument("--clean", action="store_true", help="Xóa ảnh/nhãn cũ ở out-dir trước khi ghi")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    ndjson_files = [Path(p) for p in args.ndjson]
    if args.ndjson_dir:
        ndjson_files.extend(sorted(Path(args.ndjson_dir).glob("*.ndjson")))
    if not ndjson_files:
        raise ValueError("Cần truyền --ndjson hoặc --ndjson-dir")

    out_dir = Path(args.out_dir)
    if args.clean:
        for sub in ("images", "labels"):
            for sp in ("train", "dev", "test"):
                d = out_dir / sub / sp
                if d.exists():
                    for old in d.glob("*"):
                        if old.is_file():
                            old.unlink()

    all_items = []
    for p in ndjson_files:
        items, src_names = load_ndjson_items(
            p, args.min_box_size, args.cigarette_only, args.max_per_source, args.keep_empty, args.seed
        )
        print(f"Loaded {p.name}: selected={len(items)} | source_classes={src_names}")
        all_items.extend(items)

    print(f"Total to download: {len(all_items)} images -> {out_dir}")
    counts = {"train": 0, "dev": 0, "test": 0}
    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(download_one, it, out_dir) for it in all_items]
        for idx, fut in enumerate(as_completed(futures), 1):
            split, ok, info = fut.result()
            if ok:
                counts[split] += 1
            else:
                failed.append(info)
            if idx % 500 == 0 or idx == len(all_items):
                print(f"Progress: {idx}/{len(all_items)} | counts={counts} | failed={len(failed)}")

    names = {0: "cigarette"} if args.cigarette_only else {0: "smoking", 1: "cigarette"}
    cfg = {
        "path": str(out_dir.resolve()),
        "train": "images/train",
        "val": "images/dev",
        "test": "images/test",
        "names": names,
    }
    (out_dir / "data.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"DONE! Saved to {out_dir} | counts={counts} | classes={names} | failed={len(failed)}")
    if failed:
        print("Sample failures:", failed[:5])


if __name__ == "__main__":
    main()
