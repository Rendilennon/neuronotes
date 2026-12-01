import os, random, sys
import torch
from app import model, LABELS
from utils.preprocess import preprocess

if len(sys.argv) < 2:
    print('Cara pakai: python tes_akurasi.py "C:\\folder\\dataset_test_asli"')
    sys.exit(1)

root = sys.argv[1]
if not os.path.isdir(root):
    print(f'Folder tidak ditemukan: "{root}"')
    print("Ganti argumen dengan path asli folder test yang berisi subfolder happy, neutral, sad.")
    sys.exit(1)

EXT_IMG = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
# Mapping default jika dataset memakai folder angka 1-7 (RAF-DB):
# 1: Surprise, 2: Fear, 3: Disgust, 4: Happiness, 5: Sadness, 6: Anger, 7: Neutral
RAFDB_MAP = {
    "happy": ["4", "1"],
    "neutral": ["7"],
    "sad": ["2", "3", "5", "6"],
}

subdirs = {
    name.lower(): name
    for name in os.listdir(root)
    if os.path.isdir(os.path.join(root, name))
}

use_rafdb = not any(lbl.lower() in subdirs for lbl in LABELS) and any(
    str(i) in subdirs for i in range(1, 8)
)
if use_rafdb:
    print("Terdeteksi folder angka 1-7, memakai mapping:", RAFDB_MAP)

benar = total = 0
for label in LABELS:
    if use_rafdb:
        target_folders = [subdirs[k] for k in RAFDB_MAP[label] if k in subdirs]
    else:
        folder_name = subdirs.get(label.lower())
        target_folders = [folder_name] if folder_name else []

    if not target_folders:
        print(f"Subfolder untuk '{label}' tidak ada di {root}, dilewati.")
        continue

    semua_file = []
    for folder_name in target_folders:
        d = os.path.join(root, folder_name)
        semua_file.extend(
            os.path.join(d, f) for f in os.listdir(d)
            if os.path.isfile(os.path.join(d, f)) and f.lower().endswith(EXT_IMG)
        )

    if not semua_file:
        print(f"{label}: 0/0 (tidak ada file gambar)")
        continue
    files = random.sample(semua_file, min(40, len(semua_file)))
    ok = 0
    for fpath in files:
        with torch.no_grad():
            pred = LABELS[model(preprocess(fpath)).argmax(1).item()]
        ok += pred == label
    print(label, f"{ok}/{len(files)}")
    benar += ok
    total += len(files)

if total == 0:
    print("Tidak ada gambar yang diuji.")
    print("Subfolder yang ada di folder tersebut:", sorted(subdirs.values()) or "(kosong)")
else:
    print("akurasi sampel:", round(benar / total, 3))
