"""Cek urutan label model teks. Jalankan: python tes_model_teks.py"""
import app
kalimat = [
    "Hari ini aku senang banget, semua berjalan lancar dan aku tertawa seharian.",
    "Aku sedih sekali, rasanya ingin menangis dan semuanya terasa berat.",
    "Hari ini biasa saja, tidak ada kejadian yang spesial.",
]
tok, m = app.get_text_model()
import torch
for k in kalimat:
    with torch.no_grad():
        p = torch.softmax(m(**tok(k, return_tensors="pt", truncation=True, max_length=256)).logits, dim=1)[0].tolist()
    print([round(x, 2) for x in p], "->", k[:40])
print("Urutan TEXT_LABELS saat ini:", app.TEXT_LABELS)
