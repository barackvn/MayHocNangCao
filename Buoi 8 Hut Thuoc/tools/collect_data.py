"""
Công cụ thu thập & chuẩn bị dữ liệu thô cho 2 dự án:
  - smoking:    0: smoking, 1: cigarette  -> lưu vào data/raw_smoking/
  - fire_smoke: 0: smoke,   1: fire       -> lưu vào data/raw_fire_smoke/

Hỗ trợ 4 chế độ:
  1. hf-fire    : Tải dataset Khói & Lửa từ Hugging Face (Hajorda/flameye-wildfire-detection)
  2. gh-smoking : Tải dataset Hút thuốc / Thuốc lá từ GitHub (luthfajr/driver-inattention-detection)
  3. crawl      : Tải ảnh theo từ khóa từ Bing (dùng icrawler hoặc fallback requests)
  4. video      : Cắt khung hình từ file video .mp4 / .avi
"""

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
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


def file_md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_hf_fire(args):
    from huggingface_hub import snapshot_download

    repo_id = args.repo
    out_dir = RAW_DIRS["fire_smoke"]
    print(f"[hf-fire] Đang tải {repo_id} từ Hugging Face...")
    local_repo = Path(snapshot_download(repo_id=repo_id, repo_type="dataset"))
    print(f"[hf-fire] Đã tải về cache: {local_repo}")

    # Tìm tất cả cặp ảnh + nhãn .txt chuẩn YOLO
    img_exts = {".jpg", ".jpeg", ".png", ".webp"}
    images = [p for p in local_repo.rglob("*") if p.suffix.lower() in img_exts]
    print(f"[hf-fire] Tìm thấy {len(images)} ảnh. Đang copy tối đa {args.limit} ảnh + remap nhãn...")

    # Hajorda/flameye-wildfire-detection: 0=fire, 1=smoke -> remap sang 0=smoke, 1=fire
    remap = {0: 1, 1: 0}
    copied = 0
    for img_p in images:
        if copied >= args.limit:
            break
        if not is_valid_image(img_p):
            continue

        # Tìm file label tương ứng (labels/.../<stem>.txt hoặc cùng thư mục)
        lbl_p = None
        parts = list(img_p.parts)
        if "images" in parts:
            idx = parts.index("images")
            cand = Path(*parts[:idx], "labels", *parts[idx + 1 :]).with_suffix(".txt")
            if cand.exists():
                lbl_p = cand
        if lbl_p is None:
            cand = img_p.with_suffix(".txt")
            if cand.exists():
                lbl_p = cand

        dest_name = f"hf_{copied:05d}{img_p.suffix.lower()}"
        dest_img = out_dir / dest_name
        shutil.copy2(img_p, dest_img)

        if lbl_p is not None:
            new_lines = []
            with open(lbl_p, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    tokens = line.strip().split()
                    if len(tokens) == 5:
                        cls_id = int(float(tokens[0]))
                        mapped_id = remap.get(cls_id, cls_id) if "flameye" in repo_id else cls_id
                        new_lines.append(f"{mapped_id} " + " ".join(tokens[1:]))
            with open(dest_img.with_suffix(".txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(new_lines))
        copied += 1

    print(f"[hf-fire] Hoàn tất! Đã lưu {copied} ảnh vào {out_dir}")


def cmd_gh_smoking(args):
    out_dir = RAW_DIRS["smoking"]
    zip_url = "https://github.com/luthfajr/driver-inattention-detection/archive/refs/heads/main.zip"
    print(f"[gh-smoking] Đang tải repo từ {zip_url}...")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        zip_file = tmp_path / "repo.zip"
        r = requests.get(zip_url, timeout=120)
        r.raise_for_status()
        zip_file.write_bytes(r.content)

        with zipfile.ZipFile(zip_file, "r") as zf:
            zf.extractall(tmp_path)

        # Tìm các file label có chứa class cigarette/smoking
        import yaml
        yaml_files = list(tmp_path.rglob("data.yaml"))
        cigarette_ids = set()
        for yf in yaml_files:
            with open(yf, "r", encoding="utf-8", errors="ignore") as f:
                cfg = yaml.safe_load(f) or {}
            names = cfg.get("names", [])
            if isinstance(names, dict):
                for k, v in names.items():
                    if any(w in str(v).lower() for w in ("smok", "cigar")):
                        cigarette_ids.add(int(k))
            elif isinstance(names, list):
                for idx, v in enumerate(names):
                    if any(w in str(v).lower() for w in ("smok", "cigar")):
                        cigarette_ids.add(idx)

        print(f"[gh-smoking] Các class liên quan thuốc lá tìm thấy trong data.yaml: {cigarette_ids}")
        img_exts = {".jpg", ".jpeg", ".png"}
        copied = 0
        for lbl_p in tmp_path.rglob("*.txt"):
            if lbl_p.name.lower() in ("readme.txt", "requirements.txt", "classes.txt"):
                continue
            lines = [ln.strip().split() for ln in lbl_p.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
            matched = [ln for ln in lines if len(ln) == 5 and int(float(ln[0])) in cigarette_ids]
            if not matched:
                continue

            # Tìm ảnh tương ứng
            img_p = None
            parts = list(lbl_p.parts)
            if "labels" in parts:
                idx = parts.index("labels")
                for ext in img_exts:
                    cand = Path(*parts[:idx], "images", *parts[idx + 1 :]).with_suffix(ext)
                    if cand.exists():
                        img_p = cand
                        break
            if img_p is None:
                for ext in img_exts:
                    cand = lbl_p.with_suffix(ext)
                    if cand.exists():
                        img_p = cand
                        break
            if img_p is None or not is_valid_image(img_p):
                continue

            dest_img = out_dir / f"gh_smk_{copied:05d}{img_p.suffix.lower()}"
            shutil.copy2(img_p, dest_img)
            # Map thành class 1 (cigarette) để người dùng kiểm tra/gán thêm class 0 (smoking) trên Web Labeler
            with open(dest_img.with_suffix(".txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(f"1 {' '.join(ln[1:])}" for ln in matched))
            copied += 1
            if copied >= args.limit:
                break

        print(f"[gh-smoking] Hoàn tất! Đã trích xuất {copied} ảnh có nhãn thuốc lá vào {out_dir}")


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
        print("[crawl] Chưa cài icrawler -> dùng fallback Bing HTML image fetcher...")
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
    p_hf.add_argument("--repo", default="Hajorda/flameye-wildfire-detection", help="Hugging Face dataset repo")
    p_hf.add_argument("--limit", type=int, default=400, help="Số ảnh tối đa tải về")
    p_hf.set_defaults(func=cmd_hf_fire)

    p_gh = sub.add_parser("gh-smoking", help="Tải dữ liệu thuốc lá từ GitHub")
    p_gh.add_argument("--limit", type=int, default=300, help="Số ảnh tối đa trích xuất")
    p_gh.set_defaults(func=cmd_gh_smoking)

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
