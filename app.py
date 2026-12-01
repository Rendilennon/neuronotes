import os
from datetime import datetime

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
import torch
from PIL import Image, ImageOps

torch.set_num_threads(1)
from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy

from utils.model_def import build_model
from utils.preprocess import preprocess
from utils.refleksi import detect_theme, detect_mood_keywords, generate_refleksi

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "journal.db")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
db = SQLAlchemy(app)

SARAN = {
    "happy": "Kamu terlihat senang. Tulis apa yang bikin harimu bagus supaya bisa dibaca lagi nanti.",
    "neutral": "Harimu terasa biasa saja. Coba catat satu hal kecil yang kamu syukuri hari ini.",
    "sad": "Kamu terlihat sedih. Tulis apa yang kamu rasakan, pelan-pelan saja.",
}

# model dimuat sekali saat aplikasi start (MobileNetV2 transfer learning, RGB)
MODEL_PATH = os.path.join(BASE_DIR, "model", "model_mood.pt")
_ckpt = torch.load(MODEL_PATH, map_location="cpu")
LABELS = list(_ckpt.get("class_names", ["happy", "neutral", "sad"]))   # urutan dari training
model = build_model(len(LABELS))
model.load_state_dict(_ckpt["state_dict"])
model.eval()


# ---- model teks (opsional, dimuat saat dipakai pertama kali) ----
_fp32_path = os.path.join(BASE_DIR, "model", "text_model_fp32.pt")
_default_text_path = os.path.join(BASE_DIR, "model", "text_model.pt")
TEXT_MODEL_PATH = _fp32_path if os.path.exists(_fp32_path) else _default_text_path
TEXT_TOKENIZER = os.environ.get("TEXT_TOKENIZER", "cahya/roberta-base-indonesian-522M")
# PENTING: urutan ini harus sama dengan urutan label saat training model teks.
TEXT_LABELS = ["neutral", "sad", "happy"]
_text = {}


def get_text_model():
    if "model" not in _text:
        from transformers import AutoTokenizer, RobertaConfig, RobertaForSequenceClassification
        cfg = RobertaConfig(vocab_size=52000, max_position_embeddings=514, type_vocab_size=1,
                            num_hidden_layers=12, hidden_size=768, num_attention_heads=12,
                            intermediate_size=3072, pad_token_id=1, bos_token_id=0,
                            eos_token_id=2)
        cfg.num_labels = 3
        m = RobertaForSequenceClassification(cfg)
        res = m.load_state_dict(torch.load(TEXT_MODEL_PATH, map_location="cpu"), strict=False)
        bad = [k for k in list(res.missing_keys) + list(res.unexpected_keys) if "position_ids" not in k]
        if bad:
            raise RuntimeError("Bobot model teks tidak cocok dengan arsitektur: " + ", ".join(bad[:5]))
        m.eval()
        _text["tok"] = AutoTokenizer.from_pretrained(TEXT_TOKENIZER)
        _text["model"] = m
    return _text["tok"], _text["model"]


class Entry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tanggal = db.Column(db.DateTime, default=datetime.now)
    emosi = db.Column(db.String(10), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    catatan = db.Column(db.Text, default="")

    def __init__(self, emosi=None, confidence=None, catatan="", **kwargs):
        super().__init__(**kwargs)
        self.emosi = emosi
        self.confidence = confidence
        self.catatan = catatan


with app.app_context():
    db.create_all()


@app.route("/")
def index():
    return render_template("index.html")


def _extract_rgb_info(file_storage):
    """Ambil ringkasan metadata RGB dari foto untuk ditampilkan di UI."""
    file_storage.stream.seek(0)
    img = ImageOps.exif_transpose(Image.open(file_storage)).convert("RGB")
    w, h = img.size
    arr = np.asarray(img.resize((224, 224)), dtype="float32")
    mean_r, mean_g, mean_b = [round(float(v), 1) for v in arr.mean(axis=(0, 1))]
    file_storage.stream.seek(0)
    return {
        "format": "RGB 3-Channel",
        "original_size": f"{w}×{h} px",
        "model_input": "224×224×3",
        "mean_rgb": [mean_r, mean_g, mean_b],
        "description": (
            f"Foto ({w}×{h} px) dikonversi ke format citra RGB 3-channel (Red, Green, Blue) "
            f"berukuran 224×224 piksel dengan rata-rata intensitas R={mean_r}, G={mean_g}, B={mean_b} "
            "sebelum dianalisis oleh model MobileNetV2."
        ),
    }


@app.route("/analyze", methods=["POST"])
def analyze():
    f = request.files.get("image")
    if not f or not f.filename:
        return jsonify(error="Belum ada foto. Pilih foto atau ambil dari kamera."), 400
    if not (f.mimetype or "").startswith("image/"):
        return jsonify(error="File harus berupa gambar (JPG atau PNG)."), 400
    try:
        rgb_info = _extract_rgb_info(f)
        x = preprocess(f)
    except Exception:
        return jsonify(error="Gambar tidak bisa dibaca. Coba foto lain."), 400
    with torch.no_grad():
        probs = torch.softmax(model(x), dim=1)[0].tolist()
    i = max(range(len(LABELS)), key=lambda k: probs[k])
    return jsonify(
        emotion=LABELS[i],
        confidence=round(probs[i], 4),
        probabilities={l: round(p, 4) for l, p in zip(LABELS, probs)},
        saran=SARAN[LABELS[i]],
        rgb_info=rgb_info,
    )


@app.route("/analyze_text", methods=["POST"])
def analyze_text():
    d = request.get_json(silent=True) or {}
    text = str(d.get("text", "")).strip()
    if not text:
        return jsonify(error="Teks masih kosong. Tulis beberapa kalimat dulu."), 400
    if len(text) > 2000:
        return jsonify(error="Teks terlalu panjang (maksimal 2000 karakter)."), 400
    if not os.path.exists(TEXT_MODEL_PATH):
        return jsonify(error="File model teks (text_model_fp32.pt / text_model.pt) tidak ditemukan."), 503
    try:
        tok, tmodel = get_text_model()
    except ImportError:
        return jsonify(error="Library transformers belum terpasang (pip install transformers)."), 503
    except Exception as e:
        return jsonify(error=f"Model teks gagal dimuat: {e}"), 503
    enc = tok(text, return_tensors="pt", truncation=True, max_length=256)
    with torch.no_grad():
        probs = torch.softmax(tmodel(**enc).logits, dim=1)[0].tolist()
    i = max(range(len(TEXT_LABELS)), key=lambda k: probs[k])
    return jsonify(
        emotion=TEXT_LABELS[i],
        confidence=round(probs[i], 4),
        probabilities={l: round(p, 4) for l, p in zip(TEXT_LABELS, probs)},
        saran=SARAN[TEXT_LABELS[i]],
    )


@app.route("/save", methods=["POST"])
def save():
    d = request.get_json(silent=True) or {}
    if d.get("emotion") not in LABELS:
        return jsonify(error="Emosi tidak valid."), 400
    try:
        conf = float(d.get("confidence", 0))
    except (TypeError, ValueError):
        return jsonify(error="Confidence tidak valid."), 400
    e = Entry(emosi=d["emotion"], confidence=conf, catatan=str(d.get("catatan", ""))[:2000])
    db.session.add(e)
    db.session.commit()
    return jsonify(message="Tersimpan", id=e.id), 201


@app.route("/history")
def history():
    rows = Entry.query.order_by(Entry.tanggal.desc()).limit(100).all()
    return jsonify([{"id": r.id, "tanggal": r.tanggal.strftime("%d %b %Y, %H:%M"),
                     "emotion": r.emosi, "confidence": r.confidence,
                     "catatan": r.catatan} for r in rows])


@app.route("/refleksi", methods=["POST"])
@app.route("/quote", methods=["POST"])
def get_refleksi():
    try:
        d = request.get_json(silent=True) or {}
        text = str(d.get("text", "")).strip()
        selected_mood = d.get("emotion")

        # Tentukan tema catatan
        tema = detect_theme(text)

        # Tentukan mood untuk refleksi
        mood = None

        # 1. Gunakan selected_mood bila sudah ada analisis atau koreksi dari user
        if selected_mood in LABELS:
            mood = selected_mood

        # 2. Kata kunci emosi sebagai cadangan
        if not mood:
            kw_mood = detect_mood_keywords(text)
            if kw_mood:
                mood = kw_mood

        if mood not in LABELS:
            mood = "neutral"

        paragraf = generate_refleksi(text, mood, tema)
        return jsonify(
            refleksi=paragraf,
            quote=paragraf,
            emotion=mood,
            tema=tema,
            sumber="Jurnal Mood"
        )
    except Exception:
        fallback_p = generate_refleksi(text if "text" in locals() else "", "neutral", "umum")
        return jsonify(
            refleksi=fallback_p,
            quote=fallback_p,
            emotion="neutral",
            tema="umum",
            sumber="Jurnal Mood"
        )


@app.route("/entry/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    e = Entry.query.get(entry_id)
    if not e:
        return jsonify(error="Entri tidak ditemukan."), 404
    db.session.delete(e)
    db.session.commit()
    return jsonify(message="Entri berhasil dihapus.", id=entry_id)


@app.route("/stats")
def stats():
    rows = Entry.query.order_by(Entry.tanggal.desc()).all()
    total = len(rows)
    counts = {"happy": 0, "neutral": 0, "sad": 0}
    for r in rows:
        if r.emosi in counts:
            counts[r.emosi] += 1
    pct_positive = round((counts["happy"] / total * 100), 1) if total > 0 else 0
    dominant = max(counts, key=counts.get) if total > 0 else "neutral"
    return jsonify(
        total=total,
        counts=counts,
        positive_percentage=pct_positive,
        dominant_mood=dominant
    )


if __name__ == "__main__":
    app.run(debug=True)
