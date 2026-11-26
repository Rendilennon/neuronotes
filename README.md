# Jurnal Mood (CNN)

1. Taruh `emotion_cnn.pt` (hasil training Colab) di folder `model/`.
2. Lokal: `pip install -r requirements.txt` lalu `python app.py` (buka http://127.0.0.1:5000).
3. PythonAnywhere: clone repo, buat virtualenv, install, isi file WSGI dengan `wsgi_pythonanywhere.py`, Reload.

## Model teks (opsional)
Taruh `text_model.pt` di `model/`. Perlu `pip install transformers`. Saat dipakai pertama kali,
tokenizer diunduh dari Hugging Face (butuh internet, hanya sekali). Atur `TEXT_TOKENIZER` dan
`TEXT_LABELS` di `app.py` kalau tidak sesuai dengan saat training.
