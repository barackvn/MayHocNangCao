"""
Công cụ thu thập & chuẩn bị dữ liệu thô cho 2 dự án:
  - smoking:    0: smoking, 1: cigarette  -> lưu vào data/raw_smoking/
  - fire_smoke: 0: smoke,   1: fire       -> lưu vào data/raw_fire_smoke/

Hỗ trợ 4 chế độ:
  1. hf-fire    : Tải mẫu Khói & Lửa từ Hugging Face (betasecond/jimei-fire-smoke-yolo-dataset)
  2. hf-smoking : Tải mẫu Hút thuốc từ Hugging Face (ccclllwww/smoking_img_final) + Auto-Label gợi ý
  3. crawl      : Tải ảnh theo từ khóa từ Bing
  4. video      : Cắt khung hình từ file video .mp4 / .avi
"""

import argparse
import re
import shutil
from pathlib import Path

import cv2
import requests
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIRS = {
    "smoking": DATA_DIR / "raw_smoking",
    "fire_smoke": DATA_DIR / "raw_fire_smoke",
}

for d in RAW_DIRS.values():
    d.mkdir(parents=True, exist_ok=True)


def is_valid_image(img_path: Path) -> bool:
    try:
        with Image.open(img_path) as im:
            im.verify()
        return True
    except Exception:
        return False


def cmd_hf_fire(args):
    from huggingface_hub import HfApi, hf_hub_download

    repo_id = args.repo
    out_dir = RAW_DIRS["fire_smoke"]
    print(f"[hf-fire] Đang lấy tối đa {args.limit} ảnh từ {repo_id} (test/images)...")
    api = HfApi()
    img_exts = (".jpg", ".jpeg", ".png")

    # betasecond/jimei-fire-smoke-yolo-dataset: 0=Fire, 1=Smoke -> remap sang 0=smoke, 1=fire
    remap = {0: 1, 1: 0}
    copied = 0
    for sub in ("test/images", "valid/images", "train/images"):
        if copied >= args.limit:
            break
        try:
            tree = api.list_repo_tree(repo_id=repo_id, path_in_repo=sub, repo_type="dataset")
        except Exception:
            continue
        for entry in tree:
            if copied >= args.limit:
                break
            fpath = entry.path
            if not fpath.lower().endswith(img_exts):
                continue
            lbl_repo_path = fpath.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt"
            img_url = f"https://huggingface.co/datasets/{repo_id}/resolve/main/{requests.utils.quote(fpath)}"
            lbl_url = f"https://huggingface.co/datasets/{repo_id}/resolve/main/{requests.utils.quote(lbl_repo_path)}"
            dest_img = out_dir / f"hf_fire_{copied:05d}{Path(fpath).suffix.lower()}"
            try:
                ir = requests.get(img_url, timeout=20)
                lr = requests.get(lbl_url, timeout=20)
                if ir.status_code != 200 or lr.status_code != 200:
                    continue
                dest_img.write_bytes(ir.content)
                if not is_valid_image(dest_img):
                    dest_img.unlink(missing_ok=True)
                    continue
                lbl_text = lr.text
            except Exception:
                dest_img.unlink(missing_ok=True)
                continue

            new_lines = []
            for line in lbl_text.splitlines():
                tokens = line.strip().split()
                if len(tokens) == 5:
                    cls_id = int(float(tokens[0]))
                    mapped_id = remap.get(cls_id, cls_id)
                    new_lines.append(f"{mapped_id} " + " ".join(tokens[1:]))
            dest_img.with_suffix(".txt").write_text("\n".join(new_lines), encoding="utf-8")
            copied += 1

    print(f"[hf-fire] Hoàn tất! Đã lưu {copied} ảnh + nhãn vào {out_dir}")


def cmd_hf_smoking(args):
    from huggingface_hub import HfApi, hf_hub_download

    repo_id = args.repo
    out_dir = RAW_DIRS["smoking"]
    print(f"[hf-smoking] Đang lấy tối đa {args.limit} ảnh từ {repo_id} (images/test/smoking)...")
    api = HfApi()

    # Tải model pretrained để tự gán nhãn gợi ý ban đầu nếu --autolabel
    model = None
    if args.autolabel:
        try:
            from ultralytics import YOLO
            model = YOLO("yolo11n.pt")
            print("[hf-smoking] Đã nạp yolo11n.pt để gợi ý khung ban đầu.")
        except Exception as e:
            print("[hf-smoking] Bỏ qua Auto-Label:", e)

    copied = 0
    for sub in ("images/test/smoking", "images/val/smoking", "images/train/smoking"):
        if copied >= args.limit:
            break
        try:
            tree = api.list_repo_tree(repo_id=repo_id, path_in_repo=sub, repo_type="dataset")
        except Exception:
            continue
        for entry in tree:
            if copied >= args.limit:
                break
            fpath = entry.path
            if not fpath.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            img_url = f"https://huggingface.co/datasets/{repo_id}/resolve/main/{requests.utils.quote(fpath)}"
            dest_img = out_dir / f"hf_smk_{copied:05d}{Path(fpath).suffix.lower()}"
            try:
                ir = requests.get(img_url, timeout=20)
                if ir.status_code != 200:
                    continue
                dest_img.write_bytes(ir.content)
                if not is_valid_image(dest_img):
                    dest_img.unlink(missing_ok=True)
                    continue
            except Exception:
                dest_img.unlink(missing_ok=True)
                continue

            if model is not None:
                results = model.predict(source=str(dest_img), conf=0.25, verbose=False)
                lines = []
                for r in results:
                    names = r.names
                    for b in r.boxes:
                        cname = str(names[int(b.cls[0])]).lower()
                        if "cigar" in cname or "vape" in cname:
                            cid = 1
                        elif "smok" in cname or "person" in cname:
                            cid = 0
                        else:
                            continue
                        xc, yc, w, h = [float(v) for v in b.xywhn[0].tolist()]
                        lines.append(f"{cid} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}")
                if lines:
                    dest_img.with_suffix(".txt").write_text("\n".join(lines), encoding="utf-8")
            copied += 1

    print(f"[hf-smoking] Hoàn tất! Đã lưu {copied} ảnh vào {out_dir}")


def cmd_crawl(args):
    out_dir = RAW_DIRS[args.project]
    existing = len(list(out_dir.glob("*")))
    print(f"[crawl] Đang tìm và tải tối đa {args.limit} ảnh cho '{args.query}' -> {out_dir}")

    try:
        from icrawler.builtin import BingImageCrawler
        crawler = BingImageCrawler(storage={"root_dir": str(out_dir)})
        crawler.crawl(keyword=args.query, max_num=args.limit, file_idx_offset=existing)
        print("[crawl] Hoàn tất bằng icrawler (BingImageCrawler).")
    except ImportError:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        search_url = f"https://www.bing.com/images/search?q={requests.utils.quote(args.query)}&form=HDRSC2"
        resp = requests.get(search_url, headers=headers, timeout=20)
        urls = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', resp.text)
        saved = 0
        for u in urls:
            if saved >= args.limit:
                break
            try:
                ir = requests.get(u, headers=headers, timeout=10)
                if ir.status_code == 200 and "image" in ir.headers.get("Content-Type", ""):
                    dest = out_dir / f"crawl_{existing + saved:05d}.jpg"
                    dest.write_bytes(ir.content)
                    if is_valid_image(dest):
                        saved += 1
                    else:
                        dest.unlink(missing_ok=True)
            except Exception:
                continue
        print(f"[crawl] Đã tải {saved} ảnh vào {out_dir}")


def cmd_video(args):
    out_dir = RAW_DIRS[args.project]
    cap = cv2.VideoCapture(args.source)
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được video: {args.source}")

    stem = Path(args.source).stem
    idx = 0
    saved = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if idx % args.every == 0:
            dest = out_dir / f"vid_{stem}_{idx:06d}.jpg"
            cv2.imwrite(str(dest), frame)
            saved += 1
            if args.limit and saved >= args.limit:
                break
        idx += 1
    cap.release()
    print(f"[video] Đã cắt {saved} khung hình vào {out_dir}")


def main():
    parser = argparse.ArgumentParser(description="Thu thập dữ liệu thô cho Smoking & Fire/Smoke Detection")
    sub = parser.add_subparsers(dest="command", required=True)

    p_hf = sub.add_parser("hf-fire", help="Tải dataset Khói & Lửa từ Hugging Face")
    p_hf.add_argument("--repo", default="betasecond/jimei-fire-smoke-yolo-dataset", help="Hugging Face dataset repo")
    p_hf.add_argument("--limit", type=int, default=60, help="Số ảnh tối đa tải về")
    p_hf.set_defaults(func=cmd_hf_fire)

    p_smk = sub.add_parser("hf-smoking", help="Tải dữ liệu Hút thuốc từ Hugging Face + Auto-Label")
    p_smk.add_argument("--repo", default="ccclllwww/smoking_img_final", help="Hugging Face dataset repo")
    p_smk.add_argument("--limit", type=int, default=60, help="Số ảnh tối đa tải về")
    p_smk.add_argument("--autolabel", action="store_true", default=True, help="Tự động gán nhãn gợi ý")
    p_smk.set_defaults(func=cmd_hf_smoking)

    p_cr = sub.add_parser("crawl", help="Crawl ảnh theo từ khóa từ Bing")
    p_cr.add_argument("--project", choices=["smoking", "fire_smoke"], required=True)
    p_cr.add_argument("--query", required=True, help="Từ khóa tìm kiếm")
    p_cr.add_argument("--limit", type=int, default=50)
    p_cr.set_defaults(func=cmd_crawl)

    p_vid = sub.add_parser("video", help="Cắt ảnh từ file video")
    p_vid.add_argument("--project", choices=["smoking", "fire_smoke"], required=True)
    p_vid.add_argument("--source", required=True, help="Đường dẫn file video")
    p_vid.add_argument("--every", type=int, default=15, help="Lấy 1 ảnh mỗi N frame")
    p_vid.add_argument("--limit", type=int, default=200)
    p_vid.set_defaults(func=cmd_video)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
