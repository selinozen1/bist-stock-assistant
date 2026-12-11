"""
auth.py — Kimlik Doğrulama Modülü
Kayıt, giriş ve şifre hashleme işlemlerini yönetir.
Streamlit session_state ile entegre çalışmak üzere tasarlanmıştır.
"""

import bcrypt
import bellek

# ---------------------------------------------------------------------------
# Şifre yardımcıları
# ---------------------------------------------------------------------------

def sifreyi_hashle(password: str) -> str:
    """Şifreyi bcrypt ile hashler ve string olarak döner."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def sifre_dogrula(password: str, password_hash: str) -> bool:
    """Düz şifreyi hash ile karşılaştırır."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False

# ---------------------------------------------------------------------------
# Kayıt & Giriş
# ---------------------------------------------------------------------------

def kayit_ol(email: str, password: str, full_name: str = None, risk_profile: str = None) -> dict:
    """
    Yeni kullanıcı kaydı oluşturur.

    Dönüş:
        {"ok": True, "user_id": "..."}
        {"ok": False, "hata": "..."}
    """
    email = email.strip().lower()
    password = password.strip()

    # Basit doğrulama
    if not email or "@" not in email:
        return {"ok": False, "hata": "Geçerli bir e-posta adresi girin."}
    if len(password) < 6:
        return {"ok": False, "hata": "Şifre en az 6 karakter olmalıdır."}
    if risk_profile and risk_profile not in ("conservative", "balanced", "aggressive"):
        return {"ok": False, "hata": "Geçersiz risk profili."}

    pw_hash = sifreyi_hashle(password)
    user_id = bellek.kullanici_ekle(email, pw_hash, full_name, risk_profile)

    if user_id is None:
        return {"ok": False, "hata": "Bu e-posta adresi zaten kayıtlı."}

    return {"ok": True, "user_id": user_id}


def giris_yap(email: str, password: str) -> dict:
    """
    Kullanıcıyı doğrular.

    Dönüş:
        {"ok": True, "kullanici": {...}}   — giriş başarılı
        {"ok": False, "hata": "..."}       — hatalı e-posta/şifre
    """
    email = email.strip().lower()
    kullanici = bellek.kullanici_bul_email(email)

    if kullanici is None:
        return {"ok": False, "hata": "E-posta adresi bulunamadı."}

    if not sifre_dogrula(password, kullanici["password_hash"]):
        return {"ok": False, "hata": "Şifre hatalı."}

    # Hassas alan (hash) dönüşte çıkarılır
    guvenli = {k: v for k, v in kullanici.items() if k != "password_hash"}
    return {"ok": True, "kullanici": guvenli}
