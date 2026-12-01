import numpy as np
import torch
from PIL import Image, ImageOps

# HARUS sama dengan preprocessing saat training di Colab.
IMG_SIZE = 224
ZOOM = 0.7   # ambil 70% bagian tengah supaya wajah lebih besar (1.0 = tanpa zoom)
MEAN = np.array([0.485, 0.456, 0.406], dtype="float32")   # normalisasi ImageNet
STD = np.array([0.229, 0.224, 0.225], dtype="float32")


def preprocess(file):
    """Gambar RGB -> tensor (1, 3, 224, 224)."""
    img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
    w, h = img.size
    s = int(min(w, h) * ZOOM)
    left, top = (w - s) // 2, (h - s) // 2
    img = img.crop((left, top, left + s, top + s)).resize((IMG_SIZE, IMG_SIZE))
    arr = np.asarray(img, dtype="float32") / 255.0
    arr = (arr - MEAN) / STD
    return torch.from_numpy(arr.transpose(2, 0, 1)).unsqueeze(0).float()
