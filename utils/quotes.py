# Kompatibilitas dengan modul lama: re-export fungsi refleksi
from utils.refleksi import (
    detect_theme,
    detect_mood_keywords,
    generate_refleksi,
    is_self_harm_risk
)

# Wrapper get_quote agar backward compatible
def get_quote(mood: str, tema: str = "umum", exclude: str = None) -> str:
    return generate_refleksi(f"{mood} {tema}", mood, tema)
