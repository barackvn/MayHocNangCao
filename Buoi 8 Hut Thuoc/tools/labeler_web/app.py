"""
Trang Web Gán nhãn lại (YOLO Web Labeler) cho 2 dự án:
  - smoking:    0: smoking, 1: cigarette  (từ data/raw_smoking -> data/dataset_smoking)
  - fire_smoke: 0: smoke,   1: fire       (từ data/raw_fire_smoke -> data/dataset_fire_smoke)

Chạy: python tools/labeler_web/app.py
Mở trình duyệt: http://localhost:8000
"""

import random
import shutil
from collections import Counter
from pathlib import Path
from typing import Dict, List

import uvicorn
import yaml
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = Path(__file__).resolve().parent / "static"

PROJECTS = {
    "smoking": {
        "title": "Dự án 1: Hút thuốc (Smoking + Cigarette)",
        "raw_dir": DATA_DIR / "raw_smoking",
        "dataset_dir": DATA_DIR / "dataset_smoking",
        "classes": ["smoking", "cigarette"],
        "colors": ["#ef4444", "#f59e0b"],
        "hf_prelabel": ("Enos-123/smoking-detection", "best.pt"),
    },
    "fire_smoke": {
        "title": "Dự án 2: Khói & Lửa (Smoke + Fire)",
        "raw_dir": DATA_DIR / "raw_fire_smoke",
        "dataset_dir": DATA_DIR / "dataset_fire_smoke",
        "classes": ["smoke", "fire"],
        "colors": ["#38bdf8", "#f97316"],
        "hf_prelabel": ("rabahdev/fire-smoke-yolov8n", "best.pt"),
    },
}

for cfg in PROJECTS.values():
    cfg["raw_dir"].mkdir(parents=True, exist_ok=True)
    cfg["dataset_dir"].mkdir(parents=True, exist_ok=True)

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
_MODEL_CACHE: Dict[str, object] = {}

app = FastAPI(title="YOLO Web Labeler - Buoi 8")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class BoxItem(BaseModel):
    cls: int
    xc: float
    yc: float
    w: float
    h: float


class SaveLabelsReq(BaseModel):
    boxes: List[BoxItem]


class ExportReq(BaseModel):
    train_ratio: float = 0.70
    dev_ratio: float = 0.15
    test_ratio: float = 0.15
    seed: int = 42


def get_project(project: str):
    if project not in PROJECTS:
        raise HTTPException(status_code=404, detail=f"Project '{project}' không tồn tại.")
    return PROJECTS[project]


def read_yolo_txt(txt_path: Path) -> List[dict]:
    if not txt_path.exists():
        return []
    boxes = []
    for line in txt_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.strip().split()
        if len(parts) == 5:
            try:
                boxes.append({
                    "cls": int(float(parts[0])),
                    "xc": float(parts[1]),
                    "yc": float(parts[2]),
                    "w": float(parts[3]),
                    "h": float(parts[4]),
                })
            except ValueError:
                continue
    return boxes


@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/api/projects")
def list_projects():
    return {
        k: {"title": v["title"], "classes": v["classes"], "colors": v["colors"]}
        for k, v in PROJECTS.items()
    }


@app.get("/api/{project}/images")
def list_images(project: str):
    cfg = get_project(project)
    raw_dir = cfg["raw_dir"]
    items = []
    for p in sorted(raw_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in IMG_EXTS:
            lbl = p.with_suffix(".txt")
            boxes = read_yolo_txt(lbl)
            items.append({
                "name": p.name,
                "labeled": lbl.exists(),
                "box_count": len(boxes),
            })
    return {"images": items, "total": len(items), "labeled": sum(1 for x in items if x["labeled"])}


@app.get("/api/{project}/image/{filename}")
def serve_image(project: str, filename: str):
    cfg = get_project(project)
    p = (cfg["raw_dir"] / filename).resolve()
    if not p.exists() or p.parent != cfg["raw_dir"].resolve():
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh")
    return FileResponse(p)


@app.get("/api/{project}/labels/{filename}")
def get_labels(project: str, filename: str):
    cfg = get_project(project)
    img_p = cfg["raw_dir"] / filename
    if not img_p.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh")
    return {"boxes": read_yolo_txt(img_p.with_suffix(".txt"))}


@app.post("/api/{project}/labels/{filename}")
def save_labels(project: str, filename: str, req: SaveLabelsReq):
    cfg = get_project(project)
    img_p = cfg["raw_dir"] / filename
    if not img_p.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh")
    txt_p = img_p.with_suffix(".txt")
    lines = [
        f"{b.cls} {b.xc:.6f} {b.yc:.6f} {b.w:.6f} {b.h:.6f}"
        for b in req.boxes
    ]
    txt_p.write_text("\n".join(lines), encoding="utf-8")
    return {"status": "saved", "count": len(lines)}


@app.delete("/api/{project}/image/{filename}")
def delete_image(project: str, filename: str):
    cfg = get_project(project)
    img_p = (cfg["raw_dir"] / filename).resolve()
    if not img_p.exists() or img_p.parent != cfg["raw_dir"].resolve():
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh")
    img_p.unlink(missing_ok=True)
    img_p.with_suffix(".txt").unlink(missing_ok=True)
    return {"status": "deleted"}


@app.post("/api/{project}/upload")
async def upload_images(project: str, files: List[UploadFile] = File(...)):
    cfg = get_project(project)
    saved = 0
    for f in files:
        ext = Path(f.filename).suffix.lower()
        if ext in IMG_EXTS:
            dest = cfg["raw_dir"] / Path(f.filename).name
            dest.write_bytes(await f.read())
            saved += 1
    return {"uploaded": saved}


def _load_prelabel_model(project: str):
    if project in _MODEL_CACHE:
        return _MODEL_CACHE[project]
    from huggingface_hub import hf_hub_download
    from ultralytics import YOLO

    repo_id, fname = PROJECTS[project]["hf_prelabel"]
    try:
        weights = hf_hub_download(repo_id=repo_id, filename=fname)
        model = YOLO(weights)
    except Exception:
        # Fallback: tải yolo11n.pt mặc định nếu không tải được model chuyên biệt
        model = YOLO("yolo11n.pt")
    _MODEL_CACHE[project] = model
    return model


@app.post("/api/{project}/autolabel/{filename}")
def autolabel_image(project: str, filename: str, conf: float = 0.25):
    cfg = get_project(project)
    img_p = cfg["raw_dir"] / filename
    if not img_p.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh")

    model = _load_prelabel_model(project)
    results = model.predict(source=str(img_p), conf=conf, verbose=False)
    boxes = []
    target_classes = cfg["classes"]

    for r in results:
        names = r.names
        for b in r.boxes:
            src_cls = str(names[int(b.cls[0])]).lower()
            mapped_cls = None
            if project == "smoking":
                if "cigar" in src_cls or "vape" in src_cls:
                    mapped_cls = 1
                elif "smok" in src_cls or "person" in src_cls:
                    mapped_cls = 0
            else:
                if "smoke" in src_cls:
                    mapped_cls = 0
                elif "fire" in src_cls or "flame" in src_cls:
                    mapped_cls = 1

            if mapped_cls is not None and mapped_cls < len(target_classes):
                xc, yc, w, h = [float(v) for v in b.xywhn[0].tolist()]
                boxes.append({"cls": mapped_cls, "xc": xc, "yc": yc, "w": w, "h": h})

    return {"boxes": boxes, "model_names": results[0].names if results else {}}


@app.post("/api/{project}/export")
def export_dataset(project: str, req: ExportReq):
    cfg = get_project(project)
    raw_dir = cfg["raw_dir"]
    ds_dir = cfg["dataset_dir"]

    total_r = req.train_ratio + req.dev_ratio + req.test_ratio
    if abs(total_r - 1.0) > 1e-3:
        raise HTTPException(status_code=400, detail="Tổng tỷ lệ train + dev + test phải bằng 1.0")

    # Lấy tất cả ảnh đã có file .txt (chứa >= 0 dòng; file .txt rỗng dùng làm ảnh nền Hard Negative!)
    # Đồng thời lọc bỏ box quá nhỏ (< 4x4 px ở kích thước 416x416, tức w < 0.008 hoặc h < 0.008)
    labeled_pairs = []
    for p in sorted(raw_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in IMG_EXTS:
            lbl = p.with_suffix(".txt")
            if lbl.exists():
                raw_boxes = read_yolo_txt(lbl)
                boxes = [b for b in raw_boxes if b["w"] >= 0.008 and b["h"] >= 0.008]
                dom_cls = Counter(b["cls"] for b in boxes).most_common(1)[0][0] if boxes else -1
                labeled_pairs.append((p, lbl, boxes, dom_cls))

    if len(labeled_pairs) < 3:
        raise HTTPException(status_code=400, detail="Cần ít nhất 3 ảnh đã gán nhãn để chia train / dev / test.")

    # Xóa và tạo lại cấu trúc dataset_dir
    for split in ("train", "dev", "test"):
        (ds_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (ds_dir / "labels" / split).mkdir(parents=True, exist_ok=True)
        for old in (ds_dir / "images" / split).glob("*"):
            old.unlink()
        for old in (ds_dir / "labels" / split).glob("*"):
            old.unlink()

    # Stratified split theo lớp chủ đạo
    rng = random.Random(req.seed)
    by_cls: Dict[int, list] = {}
    for item in labeled_pairs:
        by_cls.setdefault(item[3], []).append(item)

    splits = {"train": [], "dev": [], "test": []}
    for cls_id, items in by_cls.items():
        rng.shuffle(items)
        n = len(items)
        if n >= 3:
            n_train = max(1, int(round(n * req.train_ratio)))
            n_dev = max(1, int(round(n * req.dev_ratio)))
            if n_train + n_dev >= n:
                n_train = max(1, n - 2)
                n_dev = 1
            splits["train"].extend(items[:n_train])
            splits["dev"].extend(items[n_train : n_train + n_dev])
            splits["test"].extend(items[n_train + n_dev :])
        else:
            splits["train"].extend(items)

    for split_name, items in splits.items():
        for img_p, lbl_p, boxes, _ in items:
            shutil.copy2(img_p, ds_dir / "images" / split_name / img_p.name)
            lines = [f"{b['cls']} {b['xc']:.6f} {b['yc']:.6f} {b['w']:.6f} {b['h']:.6f}" for b in boxes]
            (ds_dir / "labels" / split_name / lbl_p.name).write_text("\n".join(lines), encoding="utf-8")

    data_yaml = {
        "path": str(ds_dir.resolve()),
        "train": "images/train",
        "val": "images/dev",
        "test": "images/test",
        "names": {i: name for i, name in enumerate(cfg["classes"])},
    }
    with open(ds_dir / "data.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(data_yaml, f, allow_unicode=True, sort_keys=False)

    return {
        "status": "exported",
        "dataset_dir": str(ds_dir),
        "counts": {k: len(v) for k, v in splits.items()},
        "total": len(labeled_pairs),
    }


if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
