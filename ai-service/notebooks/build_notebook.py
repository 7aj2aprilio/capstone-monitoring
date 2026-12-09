"""Bangun notebook Colab MANDIRI (notebooks/train_colab_standalone.ipynb).

Kode pipeline disalin apa adanya dari ai-service/app dan ai-service/training
lewat sel %%writefile, sehingga OCR/pembersihan/anonimisasi saat training
identik dengan aplikasi. Jalankan ulang skrip ini setiap kali kode berubah:

    python notebooks/build_notebook.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "notebooks" / "train_colab_standalone.ipynb"

EMBED = [
    "app/__init__.py", "app/config.py", "app/cleaning.py", "app/extract.py", "app/anonymize.py",
    "app/preprocess.py", "app/ocr.py", "app/classify.py",
    "training/__init__.py", "training/common.py", "training/prepare_data.py", "training/run_ocr.py",
    "training/split.py", "training/metrics.py", "training/train_baseline.py", "training/train_indobert.py",
    "training/evaluate.py",
    "models/labels.json",
]

cells: list[dict] = []


def md(s: str) -> None:
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(True)})


def code(s: str, hidden: bool = False, raw: bool = False) -> None:
    meta = {"cellView": "form", "jupyter": {"source_hidden": True}} if hidden else {}
    cells.append({"cell_type": "code", "metadata": meta, "execution_count": None, "outputs": [],
                  "source": (s if raw else s.strip("\n")).splitlines(True)})


md("""
# Pelatihan Model Monitoring Dokumen: OCR Tesseract + IndoBERT

Notebook **mandiri**: tidak perlu meng-upload folder apa pun. Cukup jalankan sel dari atas ke bawah
(**Runtime → Run all**), lalu upload dataset saat diminta. Hasil akhirnya `indobert-model.zip`
yang diekstrak ke `ai-service/models/indobert/` di aplikasi.

Sebelum mulai: **Runtime → Change runtime type → T4 GPU**.

| Tahap CRISP-DM | Bagian |
|---|---|
| Business Understanding | lihat `docs/PRD.md` |
| Data Understanding | 4 |
| Data Preparation | 5–7 |
| Modelling | 8–9 |
| Evaluation | 10 |
| Deployment | 11 |

## Format dataset (`dataset.zip`)
Pilihan **A (disarankan, lengkap dengan ground truth atribut):**
```
dataset.zip
├── labels.xlsx       ← sheet "labels": file,label,gt_nomor_dokumen,gt_tanggal,gt_perihal
│   (atau labels.csv dengan kolom yang sama)
└── raw/              ← lampiran PDF/JPG/PNG (boleh bersubfolder)
```
Contoh `labels.csv`:
```
file,label,gt_nomor_dokumen,gt_tanggal,gt_perihal
sph_001.pdf,SPH,123/HK.810/GSD-R3/XI/2026,2026-11-17,Penawaran Harga Pemeliharaan AC
brosur.pdf,OUT_OF_SCOPE,,,
```
- `label` harus sama persis dengan daftar 19 label (lihat sel 4), atau `OUT_OF_SCOPE`.
- Kosongkan `gt_*` bila informasi memang tidak tercantum di dokumen.

Pilihan **B (cepat, hanya klasifikasi):** tanpa `labels.csv`, satu folder per label:
```
dataset.zip
└── raw/
    ├── SPH/            ← nama folder = label
    ├── BAKN/
    └── SPK_FPB_PO/     ← "/" diganti "_" (lihat tabel nama folder di sel 4)
```
Pada pilihan B, field-level accuracy (nomor/tanggal/perihal) tidak bisa dihitung dan akan dilewati.
""")

md("## 1. Konfigurasi")
code("""
WORK = "/content/ai-service"

# True  = PDF digital memakai text layer bila ada (SAMA dengan setelan aplikasi, disarankan)
# False = semua halaman dipaksa OCR
USE_TEXT_LAYER = True

EPOCHS, LR, BATCH, MAX_LENGTH, SEED = 8, 3e-5, 8, 512, 42

# Cara mengambil dataset: "upload" (pilih file dari komputer) atau "drive" (zip sudah ada di Google Drive)
DATASET_SOURCE = "upload"
DRIVE_ZIP = "/content/drive/MyDrive/dataset.zip"   # dipakai jika DATASET_SOURCE = "drive"
SAVE_TO_DRIVE = False                              # True = salin hasil juga ke Drive
""")

md("## 2. Install Tesseract (bahasa Indonesia + OSD) & library")
code("""
!apt-get -qq update > /dev/null
!apt-get -qq install -y tesseract-ocr tesseract-ocr-ind tesseract-ocr-osd > /dev/null
!tesseract --version | head -1
!tesseract --list-langs
# torch & transformers versi GPU sudah tersedia di Colab
!pip -q install pymupdf pytesseract opencv-python-headless python-dotenv datasets accelerate scikit-learn matplotlib openpyxl

import os
os.makedirs(WORK, exist_ok=True)
os.chdir(WORK)
os.environ.update({
    "TESSERACT_CMD": "/usr/bin/tesseract",
    "TESSERACT_LANG": "ind",
    "USE_PDF_TEXT_LAYER": str(USE_TEXT_LAYER).lower(),
    "MODEL_DIR": f"{WORK}/models/indobert",
    "LABELS_PATH": f"{WORK}/models/labels.json",
    "PROCESS_TIMEOUT": "900",   # saat training boleh lama; layanan produksi tetap 55 detik
})

import shlex, subprocess, sys
def run(cmd):
    # Jalankan skrip pipeline; hentikan notebook jika skrip error (tidak diam-diam lanjut)
    argv = shlex.split(cmd)
    if argv[0] == "python":
        argv[0] = sys.executable
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    for line in proc.stdout:
        print(line, end="")
    if proc.wait() != 0:
        raise RuntimeError(f"Perintah gagal (exit {proc.returncode}): {cmd} -- baca pesan error di atas.")

import torch, transformers
print("GPU:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "TIDAK ADA - aktifkan T4 GPU!")
print("torch", torch.__version__, "| transformers", transformers.__version__)
""")

md("""
## 3. Kode pipeline
Sel-sel berikut menulis kode yang **sama persis** dengan `ai-service/` di aplikasi
(dibuat otomatis oleh `notebooks/build_notebook.py`). Tidak perlu diubah, cukup dijalankan.
""")
folders = sorted({str(Path(rel).parent).replace("\\", "/") for rel in EMBED})
code("import os\nfor d in %r:\n    os.makedirs(d, exist_ok=True)" % folders)
for rel in EMBED:
    src = (ROOT / rel).read_text(encoding="utf-8")
    # %%writefile wajib di baris pertama sel
    code(f"%%writefile {rel}\n{src}", hidden=True, raw=True)

md("## 4. Upload & cek dataset (Data Understanding)")
code("""
import shutil, zipfile, json, re
import pandas as pd

if DATASET_SOURCE == "drive":
    from google.colab import drive
    drive.mount("/content/drive")
    zip_path = DRIVE_ZIP
else:
    from google.colab import files
    print("Pilih file dataset.zip ...")
    uploaded = files.upload()
    zip_path = next(iter(uploaded))

shutil.rmtree("data", ignore_errors=True)
os.makedirs("data", exist_ok=True)
with zipfile.ZipFile(zip_path) as z:
    z.extractall("data/_unzip")

# Izinkan zip berisi satu folder pembungkus (mis. dataset/raw/...)
base = "data/_unzip"
entries = [e for e in os.listdir(base) if not e.startswith("__MACOSX")]
if len(entries) == 1 and os.path.isdir(f"{base}/{entries[0]}") and entries[0] != "raw":
    base = f"{base}/{entries[0]}"
assert os.path.isdir(f"{base}/raw"), "Zip harus berisi folder raw/ (lihat format di atas)"
shutil.move(f"{base}/raw", "data/raw")
if os.path.exists(f"{base}/labels.xlsx"):
    # labels.xlsx (sheet "labels") diutamakan; dikonversi ke labels.csv
    xl = pd.read_excel(f"{base}/labels.xlsx", sheet_name="labels", dtype=str).fillna("")
    xl = xl.apply(lambda col: col.str.strip())
    xl[xl["file"] != ""].to_csv("data/labels.csv", index=False)
    print("labels.xlsx dikonversi ke labels.csv")
elif os.path.exists(f"{base}/labels.csv"):
    # baca dengan deteksi pemisah otomatis ("," atau ";" dari Excel), simpan ulang dengan koma
    pd.read_csv(f"{base}/labels.csv", sep=None, engine="python", dtype=str,
                encoding="utf-8-sig").fillna("").to_csv("data/labels.csv", index=False)
shutil.rmtree("data/_unzip")

labels = json.load(open("models/labels.json", encoding="utf-8"))
folder_name = {re.sub(r"[/\\\\]", "_", l): l for l in labels}
HAS_GT = os.path.exists("data/labels.csv")

if not HAS_GT:
    # Pilihan B: label dari nama folder
    rows = []
    for dirpath, _, filenames in os.walk("data/raw"):
        top = os.path.relpath(dirpath, "data/raw").split(os.sep)[0]
        for fn in filenames:
            rel = os.path.relpath(os.path.join(dirpath, fn), "data/raw").replace(os.sep, "/")
            label = folder_name.get(top, top)  # nama folder -> label resmi
            rows.append({"file": rel, "label": label, "gt_nomor_dokumen": "", "gt_tanggal": "", "gt_perihal": ""})
    pd.DataFrame(rows).to_csv("data/labels.csv", index=False)
    print("labels.csv dibuat dari nama folder (tanpa ground truth atribut).")

df = pd.read_csv("data/labels.csv", dtype=str).fillna("")
print(f"{len(df)} dokumen di labels.csv\\n")

# Field-level accuracy hanya dihitung jika ground truth atribut benar-benar diisi
gt_cols = [c for c in ("gt_nomor_dokumen", "gt_tanggal", "gt_perihal") if c in df.columns]
n_gt = int((df[gt_cols].apply(lambda r: any(v.strip() for v in r), axis=1)).sum()) if gt_cols else 0
HAS_GT = n_gt > 0
print(f"Dokumen dengan ground truth atribut: {n_gt}"
      + ("" if HAS_GT else "  -> field-level accuracy akan DILEWATI (isi kolom gt_* untuk menghitungnya)"))
if HAS_GT and n_gt < len(df):
    print("Catatan: dokumen dengan gt_* kosong dianggap 'tidak tercantum di dokumen' saat evaluasi.")
unknown = sorted(set(df.label) - set(labels) - {"OUT_OF_SCOPE"})
if unknown:
    print("PERINGATAN - label/folder tidak dikenal (akan dibuang):", unknown)
counts = df.label.value_counts().reindex(labels + ["OUT_OF_SCOPE"], fill_value=0)
display(pd.DataFrame({"nama folder (pilihan B)": [re.sub(r"[/\\\\]", "_", l) for l in counts.index],
                      "jumlah": counts.values}, index=counts.index))
print("Kelas dengan < 5 dokumen:", list(counts[(counts < 5) & (counts.index != "OUT_OF_SCOPE")].index))
""")

md("## 5. Data Preparation: ID unik, buang file rusak/di luar cakupan/duplikat")
code("""
run(f"python -m training.prepare_data")
display(pd.read_csv("data/excluded.csv"))
""")

md("## 6. OCR seluruh dataset (pipeline aplikasi) + kelompokkan near-duplicate")
code("""
flag = "" if USE_TEXT_LAYER else "--no-text-layer"
run(f"python -m training.run_ocr {flag}")

m = pd.read_csv("data/manifest.csv", dtype=str)
doc = m.doc_id.iloc[0]
print("\\n=== Contoh RAW ===")
print(open(f"data/ocr/{doc}.raw.txt", encoding="utf-8").read()[:1000])
print("\\n=== Contoh CLEAN ===")
print(open(f"data/ocr/{doc}.clean.txt", encoding="utf-8").read()[:1000])
""")

md("## 7. Split train / validation / test (per grup dokumen, stratified)")
code("""
run(f"python -m training.split --seed {SEED}")
print(open("data/splits/split_meta.json", encoding="utf-8").read())
""")

md("## 8. Modelling: baseline TF-IDF + Logistic Regression")
code("""
run(f"python -m training.train_baseline")
""")

md("## 9. Modelling: fine-tuning IndoBERT (GPU)")
code("""
run(f"python -m training.train_indobert --epochs {EPOCHS} --lr {LR} --batch {BATCH} --max-length {MAX_LENGTH} --seed {SEED}")
assert os.path.exists("models/indobert/training_meta.json"), "Training GAGAL - baca pesan error di atas sel ini."
print(open("models/indobert/training_meta.json", encoding="utf-8").read())
""")

md("## 10. Evaluation pada data uji")
code("""
skip = "" if HAS_GT else "--skip-fields"
run(f"python -m training.evaluate --split test {skip}")

from IPython.display import Markdown, Image
display(Markdown(open("reports/evaluation.md", encoding="utf-8").read().replace("](", "](reports/")))
for img in ("reports/indobert_confusion.png", "reports/baseline_confusion.png"):
    if os.path.exists(img):
        display(Image(img))

base = json.load(open("reports/baseline_metrics.json", encoding="utf-8"))
if os.path.exists("reports/indobert_metrics.json"):
    bert = json.load(open("reports/indobert_metrics.json", encoding="utf-8"))
    display(pd.DataFrame({"TF-IDF+LR": [base["accuracy"], base["macro"]["f1"]],
                          "IndoBERT": [bert["accuracy"], bert["macro"]["f1"]]},
                         index=["accuracy", "macro-F1"]))
if HAS_GT:
    errors = pd.read_csv("reports/field_errors.csv")
    print(len(errors), "kesalahan ekstraksi atribut (isi kolom 'penyebab' untuk laporan):")
    display(errors.head(30))
""")

md("""
## 11. Deployment: unduh model & laporan
- `indobert-model.zip`: ekstrak ke `ai-service/models/indobert/` di aplikasi, restart AI service,
  lalu cek `GET /health` → `classifier_available: true`.
- `laporan-evaluasi.zip`: metrik, confusion matrix, split, manifest, dan versi library untuk laporan.
""")
code("""
import datetime
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
os.makedirs("hasil/laporan", exist_ok=True)
shutil.make_archive("hasil/indobert-model", "zip", "models/indobert")

for folder in ("reports", "data/splits"):
    shutil.copytree(folder, f"hasil/laporan/{os.path.basename(folder)}", dirs_exist_ok=True)
for f in ("data/manifest.csv", "data/excluded.csv", "data/labels.csv"):
    shutil.copy(f, "hasil/laporan/")
with open("hasil/laporan/versions.txt", "w") as fh:
    fh.write(f"torch=={torch.__version__}\\ntransformers=={transformers.__version__}\\n")
!tesseract --version 2>&1 | head -1 >> hasil/laporan/versions.txt
shutil.make_archive("hasil/laporan-evaluasi", "zip", "hasil/laporan")

if SAVE_TO_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")
    dest = f"/content/drive/MyDrive/hasil-model/{stamp}"
    os.makedirs(dest, exist_ok=True)
    shutil.copy("hasil/indobert-model.zip", dest)
    shutil.copy("hasil/laporan-evaluasi.zip", dest)
    print("Disalin ke", dest)

from google.colab import files
files.download("hasil/indobert-model.zip")
files.download("hasil/laporan-evaluasi.zip")
""")

md("## (Opsional) Uji model pada satu dokumen uji")
code("""
import sys; sys.path.insert(0, WORK)
from app.classify import IndoBertClassifier
from training.common import model_text
clf = IndoBertClassifier(f"{WORK}/models/indobert")
row = pd.read_csv("data/splits/test.csv", dtype=str).iloc[0]
print("Label asli :", row.label)
print("Prediksi   :", clf.predict(model_text(row.doc_id)))
""")

nb = {
    "cells": cells,
    "metadata": {
        "accelerator": "GPU",
        "colab": {"provenance": [], "gpuType": "T4", "toc_visible": True},
        "kernelspec": {"name": "python3", "display_name": "Python 3"},
        "language_info": {"name": "python"},
    },
    "nbformat": 4,
    "nbformat_minor": 0,
}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"OK: {OUT.relative_to(ROOT)} ({len(cells)} sel)")
