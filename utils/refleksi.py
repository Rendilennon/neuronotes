import re
import zlib

# Daftar kata kunci tema
THEME_KEYWORDS = {
    "akademik": [
        "dosen", "tugas", "skripsi", "ujian", "kuliah", "kampus", "pr", "kuis",
        "nilai", "revisi", "presentasi", "skripsian", "ipk", "matkul", "mata kuliah",
        "magang", "lab", "praktikum", "sidang", "seminar", "belajar", "wisuda",
        "semester", "guru", "sekolah", "tesis", "kelas"
    ],
    "hubungan": [
        "teman", "kawan", "sahabat", "keluarga", "pacar", "orang tua", "ayah", "ibu",
        "gebetan", "pasangan", "mantan", "kekasih", "saudara", "adek", "adik", "kakak",
        "mertua", "relasi", "pertemanan", "hubungan", "crush", "suami", "istri"
    ],
    "lelah/kesehatan": [
        "lelah", "capek", "pusing", "sakit", "tidur", "istirahat", "pegal", "drop",
        "demam", "flu", "lemas", "penat", "encok", "letih", "meriang", "batuk",
        "badan", "kesehatan", "burnout", "energi", "pulih", "sembuh", "insomnia",
        "kelelahan", "stamina"
    ],
    "uang": [
        "uang", "gaji", "dompet", "boros", "bayar", "miskin", "bokek", "hutang",
        "utang", "belanja", "rekening", "biaya", "tabungan", "bayaran", "cicilan",
        "saldo", "kantong", "jajan", "finansial", "rugi", "harga", "krisis", "duit", "tarif"
    ],
}

# Deteksi kata kunci indikasi menyakiti diri (Safety Check)
SELF_HARM_KEYWORDS = [
    "bunuh diri", "mengakhiri hidup", "menyakiti diri", "tidak ingin hidup",
    "ingin mati", "pengen mati", "mau mati", "mengakhiri semuanya",
    "gak mau hidup", "ga mau hidup", "tak ingin hidup", "bunuh diriku",
    "mengakhiri nafasku", "akhiri hidup", "melukai diri", "sayat tangan"
]

# Deteksi kata kunci emosi sederhana
MOOD_KEYWORDS = {
    "sad": [
        "sedih", "kecewa", "menangis", "nangis", "patah", "galau", "marah", "kesal",
        "beban", "hancur", "buruk", "stres", "stress", "dimarahin", "dimarahi", "drop",
        "takut", "cemas", "trauma", "sepi", "duka", "payah", "gagal", "terpuruk",
        "kacau", "pilu", "berat", "hampa", "kesepian", "disalahkan", "tertekan", "depresi",
        "menyesal", "ditinggal", "kehilangan", "muak"
    ],
    "happy": [
        "senang", "bahagia", "gembira", "tertawa", "tawa", "seru", "bersyukur", "lega",
        "puas", "asik", "asyik", "hepi", "suka", "ceria", "berkah", "sukses", "menang",
        "cinta", "bangga", "cerah", "mantap", "excited", "riang", "tersenyum",
        "senyum", "lancar", "alhamdulillah", "hore", "beruntung"
    ],
    "neutral": [
        "biasa", "datar", "lumayan", "santai", "tenang", "oke", "standar", "seperti biasa",
        "biasa aja", "biasa saja", "mengalir", "normal", "rutinitas"
    ],
}

# Komponen Pembuka per mood (min 5 per mood)
PEMBUKA = {
    "happy": [
        "Membaca ceritamu hari ini ikut menghadirkan rasa hangat dan sukacita.",
        "Senang sekali melihat energi positif yang begitu mengalir dalam harimu.",
        "Kabar baik dan rasa bahagia seperti ini sungguh patut disyukuri dengan tulus.",
        "Ada rasa lega dan kebahagiaan yang nyata terpancar dari apa yang kamu ceritakan.",
        "Senyum yang kamu rasakan hari ini adalah anugerah indah yang layak dinikmati.",
    ],
    "neutral": [
        "Harimu tampak berjalan tenang dan mengalir apa adanya tanpa gejolak berlebih.",
        "Terkadang, hari yang biasa-biasa saja justru memberi jeda paling aman untuk bernapas.",
        "Membaca catatanmu, suasananya terasa stabil dan terkendali dengan cukup baik.",
        "Tidak semua hari harus penuh warna, ritme yang tenang pun punya kenyamanan tersendiri.",
        "Ada ketenangan sederhana dan kedamaian dari caramu menjalani rutinitas hari ini.",
    ],
    "sad": [
        "Terima kasih sudah berani menumpahkan apa yang terasa berat di hatimu hari ini.",
        "Sangat wajar jika kamu merasa sedih atau lelah setelah apa yang baru saja kamu lewati.",
        "Perasaan kecewa atau terluka yang kamu ceritakan ini sungguh bisa dimengerti.",
        "Membaca tulisanmu, terasa betul bahwa hari ini bukan hari yang mudah untukmu.",
        "Terkadang hal-hal tidak berjalan sesuai harapan, dan wajar sekali bila hatimu merasa pilu.",
    ],
}

# Komponen Inti per mood x tema (min 3 per kombinasi)
INTI = {
    "happy": {
        "akademik": [
            "Kerja kerasmu dalam belajar atau menyelesaikan tugas akhirnya berbuah kepuasan yang manis.",
            "Proses perkuliahan dan tugas memang menantang, tapi kamu membuktikan dirimu mampu melaluinya.",
            "Langkah kecil dalam urusan akademik hari ini membuktikan kemampuanmu semakin berkembang.",
        ],
        "hubungan": [
            "Momen kebersamaan bersama orang-orang terdekat membuat hari yang biasa jadi jauh lebih bermakna.",
            "Kebaikan dan obrolan hangat yang saling mengisi menjadi pengingat indahnya memiliki teman berbagi.",
            "Hubungan yang saling mendukung seperti ini memberi rasa aman dan sukacita yang melimpah di hatimu.",
        ],
        "lelah/kesehatan": [
            "Kondisi tubuh yang bugar dan pikiran yang segar membuat aktivitas seharian terasa jauh lebih ringan.",
            "Memberi waktu istirahat yang berkualitas terbukti membuat energimu kembali terisi penuh.",
            "Keseimbangan antara aktivitas dan jeda yang kamu jaga hari ini berbuah kenyamanan bagi tubuhmu.",
        ],
        "uang": [
            "Rasa tenang saat kebutuhan keuangan terkendali atau rezeki datang membawa kelapangan tersendiri.",
            "Kelancaran rezeki dan kemampuan mengelolanya dengan bijak hari ini pantas menjadi alasan tersenyum.",
            "Kepastian finansial dan kecukupan hari ini adalah buah manis dari ikhtiar serta kesabaranmu.",
        ],
        "umum": [
            "Saat segalanya terasa selaras dan menyenangkan, dunia terasa begitu ramah untuk dijelajahi.",
            "Kebahagiaan sederhana yang kamu rasakan hari ini adalah bukti bahwa hal-hal baik selalu ada.",
            "Merasakan rasa senang tanpa beban adalah jeda berharga di tengah padatnya rutinitas harianmu.",
        ],
    },
    "neutral": {
        "akademik": [
            "Urusan tugas atau kuliah berjalan sesuai ritmenya tanpa perlu terburu-buru mengejar ekspektasi.",
            "Menjalani rutinitas belajar dengan konsisten seperti ini pelan-pelan membangun fondasi yang kokoh.",
            "Meskipun belum ada lonjakan besar, setiap hal yang kamu pelajari tetap membawamu melangkah maju.",
        ],
        "hubungan": [
            "Dinamika dengan orang sekitar berjalan wajar dan saling menghormati ruang masing-masing.",
            "Ketenangan dalam pertemanan atau keluarga sering kali lahir dari rasa saling percaya tanpa banyak kata.",
            "Berinteraksi secukupnya dan menikmati ketenangan diri sendiri adalah pilihan yang sangat sehat.",
        ],
        "lelah/kesehatan": [
            "Kondisi fisikmu tampak stabil, meski tubuh tetap membutuhkan perhatian kecil agar tidak kelelahan.",
            "Menjaga ritme tidur dan asupan air yang cukup akan sangat membantu menjaga kestabilan energimu.",
            "Di tengah aktivitas yang datar, sempatkan meregangkan badan dan mengambil napas dalam beberapa kali.",
        ],
        "uang": [
            "Kondisi pengeluaran dan kebutuhan harian berada di jalur yang aman dan terkontrol dengan rapi.",
            "Tidak ada pengeluaran mendadak yang mengganggu, membuat pikiranmu bisa fokus pada hal lain.",
            "Ketenangan finansial di hari biasa seperti ini patut dirawat dengan tetap bijak menyisihkan tabungan.",
        ],
        "umum": [
            "Menikmati waktu yang mengalir tanpa tekanan adalah cara tubuh dan pikiran mengisi ulang ketenangan.",
            "Hari biasa adalah ruang lapang bagimu untuk sekadar hadir tanpa harus membuktikan apa pun.",
            "Kesederhanaan hari ini memberi kesempatan untuk mengamati hal-hal kecil yang biasanya terlewat.",
        ],
    },
    "sad": {
        "akademik": [
            "Teguran, nilai yang belum sesuai, atau tumpukan tugas yang rumit memang bisa membuat diri goyah.",
            "Satu hari yang mengecewakan di kampus tidak lantas menentukan siapa dirimu dan masa depanmu.",
            "Saat materi atau revisi terasa buntu, memaksakan diri terus-menerus hanya akan menguras energimu.",
        ],
        "hubungan": [
            "Gesekan dengan orang terdekat atau rasa tidak dimengerti memang menyisakan luka yang dalam di dada.",
            "Kekecewaan terhadap sikap orang lain itu valid, tapi ingatlah kamu tidak bertanggung jawab atas mereka.",
            "Bila ada jarak atau perselisihan yang menyakitkan, izinkan dirimu mundur sejenak untuk menenangkan hati.",
        ],
        "lelah/kesehatan": [
            "Tubuh dan pikiran yang dipaksa bekerja melampaui batas akhirnya mengirimkan sinyal lelah yang nyata.",
            "Rasa lelah atau pusing adalah panggilan agar kamu berhenti sejenak dan memperlakukan diri dengan lembut.",
            "Kelelahan yang menumpuk ini bukan tanda kelemahan, melainkan bukti kamu sudah menahan beban cukup lama.",
        ],
        "uang": [
            "Tekanan finansial atau kekhawatiran soal pengeluaran memang sering memicu rasa cemas yang berat.",
            "Kondisi dompet yang sedang surut bukan cerminan nilai dirimu, situasi sulit ini pasti ada jalan keluarnya.",
            "Saat kebutuhan terasa mendesak, kecemasan adalah hal yang sangat manusiawi untuk dirasakan.",
        ],
        "umum": [
            "Ada hari-hari di mana bertahan dan menarik napas perlahan sudah merupakan perjuangan yang luar biasa.",
            "Jangan terburu-buru menuntut dirimu kembali ceria jika hatimu memang masih butuh waktu beristirahat.",
            "Rasa berat yang singgah hari ini adalah bagian dari perjalanan manusiawi, bukan akhir segalanya.",
        ],
    },
}

# Komponen Penutup per mood (min 4 per mood)
PENUTUP = {
    "happy": [
        "Simpan rasa syukur ini baik-baik dan jadikan penyemangat untuk hari-hari ke depan.",
        "Nikmati momen ini sepenuhnya, dan catat apa saja hal kecil yang membuatmu tersenyum hari ini.",
        "Semoga kehangatan dan rasa bahagia ini bertahan lama menemani langkahmu selanjutnya.",
        "Rayakan harimu dengan hal sederhana yang kamu sukai malam ini.",
    ],
    "neutral": [
        "Cobalah seduh minuman hangat dan nikmati sisa harimu dengan santai.",
        "Cukup jalani apa yang ada di depan mata satu per satu tanpa tergesa-gesa.",
        "Semoga ketenangan ini terus menemanimu beristirahat malam nanti.",
        "Luangkan sedikit waktu malam ini untuk hal kecil yang membuat hatimu merasa nyaman.",
    ],
    "sad": [
        "Malam ini, lepaskan dulu tuntutan dunia dan beristirahatlah dengan lebih awal ya.",
        "Tarik napas dalam-dalam, peluk dirimu sendiri, dan ingat kamu sudah melakukan yang terbaik hari ini.",
        "Beri dirimu ruang untuk tenang, dan jika butuh, ceritakan apa yang mengganjal pada orang terpercaya.",
        "Cukup lewati hari ini perlahan, esok hari selalu membawa kesempatan baru untuk pulih.",
    ],
}


def is_self_harm_risk(text: str) -> bool:
    """Mendeteksi apakah catatan mengandung indikasi menyakiti diri."""
    if not text:
        return False
    text_lower = text.lower()
    for kw in SELF_HARM_KEYWORDS:
        if kw in text_lower:
            return True
    return False


def detect_theme(text: str) -> str:
    """Deteksi tema berdasarkan kata kunci: akademik, hubungan, lelah/kesehatan, uang, atau umum."""
    if not text:
        return "umum"
    text_lower = text.lower()
    for theme, keywords in THEME_KEYWORDS.items():
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw) + r"\b", text_lower) or kw in text_lower:
                return theme
    return "umum"


def detect_mood_keywords(text: str):
    """Deteksi mood sederhana menggunakan daftar kata kunci emosi."""
    if not text:
        return None
    text_lower = text.lower()
    scores = {"sad": 0, "happy": 0, "neutral": 0}
    for mood, keywords in MOOD_KEYWORDS.items():
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw) + r"\b", text_lower) or kw in text_lower:
                scores[mood] += 1

    best_mood = max(scores, key=scores.get)
    if scores[best_mood] > 0:
        return best_mood
    return None


def generate_refleksi(text: str, mood: str, tema: str = "umum") -> str:
    """Menyusun paragraf refleksi secara deterministik dari hash teks catatan.
    Jika ada risiko menyakiti diri, mengembalikan pesan keamanan hangat.
    """
    # 1. Pesan keselamatan jika ada indikasi menyakiti diri
    if is_self_harm_risk(text):
        return (
            "Aku mendengar betapa beratnya beban yang sedang kamu rasakan saat ini. "
            "Tolong jangan lalui ini sendirian. Kamu sangat berharga, dan ada orang-orang serta "
            "tenaga profesional yang siap merangkul dan mendengarkanmu tanpa menghakimi. "
            "Cobalah bicara dengan sahabat terdekat, keluarga, atau hubungi hotline kesehatan jiwa di 119 ekstensi 8 ya."
        )

    if mood not in PEMBUKA:
        mood = "neutral"

    pembuka_list = PEMBUKA.get(mood, PEMBUKA["neutral"])
    mood_inti = INTI.get(mood, INTI["neutral"])
    inti_list = mood_inti.get(tema, mood_inti.get("umum", INTI["neutral"]["umum"]))
    penutup_list = PENUTUP.get(mood, PENUTUP["neutral"])

    # 2. Hash deterministik menggunakan zlib.crc32
    norm_text = text.strip().lower()
    seed = zlib.crc32(norm_text.encode("utf-8"))

    p_idx = seed % len(pembuka_list)
    i_idx = (seed // len(pembuka_list)) % len(inti_list)
    t_idx = (seed // (len(pembuka_list) * len(inti_list) + 1)) % len(penutup_list)

    pembuka = pembuka_list[p_idx]
    inti = inti_list[i_idx]
    penutup = penutup_list[t_idx]

    return f"{pembuka} {inti} {penutup}"

