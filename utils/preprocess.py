import numpy as np
import torch
from PIL import Image, ImageOps

def preprocess(file):
    """Gambar -> tensor (1, 1, 48, 48), skala 0-1 (sama seperti ToTensor saat training)."""
    img = Image.open(file)
    img = ImageOps.exif_transpose(img).convert("L")
    w, h = img.size
    s = min(w, h)
    left, top = (w - s) // 2, (h - s) // 2
    img = img.crop((left, top, left + s, top + s)).resize((48, 48))
    arr = np.asarray(img, dtype="float32") / 255.0
    return torch.from_numpy(arr).reshape(1, 1, 48, 48)
