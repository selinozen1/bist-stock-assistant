import sqlite3
import json
import os
import uuid
from datetime import datetime

DB_PATH = "asistan_hafiza.db"

# ---------------------------------------------------------------------------
# Bağlantı yardımcısı
# ---------------------------------------------------------------------------

def _conn():
    """Row factory ile SQLite bağlantısı döner."""
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

# ---------------------------------------------------------------------------
# Tablo kurulumu — mevcut + yeni 4 tablo
# ---------------------------------------------------------------------------

def veritabani_hazirla():
    """Veritabanı tablolarını oluşturur (varsa atlar)."""
    conn = _conn()
    cur = conn.cursor()

    # -- Mevcut tablo --
    cur.execute('''
        CREATE TABLE IF NOT EXISTS konusmalar (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            zaman    DATETIME DEFAULT CURRENT_TIMESTAMP,
            hisse_kodu TEXT,
            rol      TEXT,       -- USER veya AGENT
            mesaj    TEXT,
            is_trade INTEGER DEFAULT 0,
            metadata TEXT        -- JSON
        )
    ''')

    # -- Kullanıcılar --
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id            TEXT PRIMARY KEY,          -- UUID as TEXT
            email         TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name     TEXT,
            risk_profile  TEXT CHECK(risk_profile IN ('conservative','balanced','aggressive')),
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # -- Portföyler --
    cur.execute('''
        CREATE TABLE IF NOT EXISTS portfolios (
            id            TEXT PRIMARY KEY,
            user_id       TEXT NOT NULL REFERENCES users(id),
            name          TEXT NOT NULL,
            base_currency TEXT DEFAULT 'TRY',
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # -- Varlıklar (master liste) --
    cur.execute('''
        CREATE TABLE IF NOT EXISTS assets (
            id         TEXT PRIMARY KEY,
            symbol     TEXT NOT NULL,
            name       TEXT,
            asset_type TEXT,     -- stock, fund, crypto, forex
            exchange   TEXT,
            currency   TEXT,
            sector     TEXT,
            UNIQUE(symbol, exchange)
        )
    ''')

    # -- Portföy varlık pozisyonları --
    cur.execute('''
        CREATE TABLE IF NOT EXISTS portfolio_holdings (
            id            TEXT PRIMARY KEY,
            portfolio_id  TEXT NOT NULL REFERENCES portfolios(id),
            asset_id      TEXT NOT NULL REFERENCES assets(id),
            quantity      REAL NOT NULL,
            average_cost  REAL,
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(portfolio_id, asset_id)
        )
    ''')

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# Mevcut sohbet fonksiyonları (değişmedi)
# ---------------------------------------------------------------------------

def mesaj_kaydet(hisse_kodu, rol, mesaj, is_trade=0, metadata=None):
    """Yeni bir mesajı veritabanına kaydeder."""
    try:
        conn = _conn()
        cur = conn.cursor()
        metadata_json = json.dumps(metadata) if metadata else None
        cur.execute(
            'INSERT INTO konusmalar (hisse_kodu, rol, mesaj, is_trade, metadata) VALUES (?, ?, ?, ?, ?)',
            (hisse_kodu.upper() if hisse_kodu else None, rol, mesaj, is_trade, metadata_json)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Hafıza kayıt hatası: {e}")


def gecmis_analiz_getir(hisse_kodu, limit=3):
    """Belirli bir hisse için geçmiş analizleri getirir."""
    try:
        conn = _conn()
        cur = conn.cursor()
        cur.execute(
            'SELECT zaman, mesaj, metadata FROM konusmalar WHERE hisse_kodu = ? AND rol = "AGENT" ORDER BY zaman DESC LIMIT ?',
            (hisse_kodu.upper(), limit)
        )
        rows = cur.fetchall()
        conn.close()
        return [{"zaman": r["zaman"], "mesaj": r["mesaj"], "detaylar": json.loads(r["metadata"]) if r["metadata"] else None} for r in rows]
    except Exception as e:
        print(f"Hafıza okuma hatası: {e}")
        return []


def sohbet_gecmisi_getir(hisse_kodu, limit=20):
    """Belirli bir hisse için tüm sohbet geçmişini getirir (USER ve AGENT)."""
    try:
        conn = _conn()
        cur = conn.cursor()
        cur.execute(
            'SELECT rol, mesaj FROM konusmalar WHERE hisse_kodu = ? ORDER BY zaman ASC LIMIT ?',
            (hisse_kodu.upper(), limit)
        )
        rows = cur.fetchall()
        conn.close()
        return [{"role": "assistant" if r["rol"] == "AGENT" else "user", "content": r["mesaj"]} for r in rows]
    except Exception as e:
        print(f"Sohbet geçmişi okuma hatası: {e}")
        return []

# ---------------------------------------------------------------------------
# Kullanıcı CRUD
# ---------------------------------------------------------------------------

def kullanici_ekle(email: str, password_hash: str, full_name: str = None, risk_profile: str = None) -> str:
    """Yeni kullanıcı ekler. Başarılı olursa UUID döner, e-posta zaten kayıtlıysa None döner."""
    try:
        user_id = str(uuid.uuid4())
        conn = _conn()
        conn.execute(
            'INSERT INTO users (id, email, password_hash, full_name, risk_profile) VALUES (?, ?, ?, ?, ?)',
            (user_id, email.lower().strip(), password_hash, full_name, risk_profile)
        )
        conn.commit()
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        return None  # e-posta zaten kayıtlı
    except Exception as e:
        print(f"Kullanıcı ekleme hatası: {e}")
        return None


def kullanici_bul_email(email: str) -> dict | None:
    """E-posta adresine göre kullanıcıyı getirir."""
    try:
        conn = _conn()
        row = conn.execute('SELECT * FROM users WHERE email = ?', (email.lower().strip(),)).fetchone()
        conn.close()
        return dict(row) if row else None
    except Exception as e:
        print(f"Kullanıcı arama hatası: {e}")
        return None


def kullanici_bul_id(user_id: str) -> dict | None:
    """ID'ye göre kullanıcıyı getirir."""
    try:
        conn = _conn()
        row = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        conn.close()
        return dict(row) if row else None
    except Exception as e:
        print(f"Kullanıcı ID arama hatası: {e}")
        return None


def kullanici_guncelle(user_id: str, full_name: str = None, risk_profile: str = None):
    """Kullanıcının adını veya risk profilini günceller."""
    try:
        conn = _conn()
        conn.execute(
            'UPDATE users SET full_name = COALESCE(?, full_name), risk_profile = COALESCE(?, risk_profile), updated_at = ? WHERE id = ?',
            (full_name, risk_profile, datetime.now().isoformat(), user_id)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Kullanıcı güncelleme hatası: {e}")

# ---------------------------------------------------------------------------
# Portföy CRUD
# ---------------------------------------------------------------------------

def portfoy_olustur(user_id: str, name: str, base_currency: str = "TRY") -> str | None:
    """Yeni portföy oluşturur. Başarılıysa portföy UUID'si döner."""
    try:
        pid = str(uuid.uuid4())
        conn = _conn()
        conn.execute(
            'INSERT INTO portfolios (id, user_id, name, base_currency) VALUES (?, ?, ?, ?)',
            (pid, user_id, name, base_currency)
        )
        conn.commit()
        conn.close()
        return pid
    except Exception as e:
        print(f"Portföy oluşturma hatası: {e}")
        return None


def portfoy_listesi_getir(user_id: str) -> list[dict]:
    """Kullanıcıya ait tüm portföyleri getirir."""
    try:
        conn = _conn()
        rows = conn.execute('SELECT * FROM portfolios WHERE user_id = ? ORDER BY created_at', (user_id,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"Portföy listeleme hatası: {e}")
        return []

# ---------------------------------------------------------------------------
# Varlık (Asset) CRUD
# ---------------------------------------------------------------------------

def varlik_ekle_veya_getir(symbol: str, asset_type: str = "stock", exchange: str = "BIST",
                            currency: str = "TRY", name: str = None, sector: str = None) -> str | None:
    """Varlığı DB'de arar; yoksa ekler. Asset UUID'si döner."""
    try:
        conn = _conn()
        row = conn.execute('SELECT id FROM assets WHERE symbol = ? AND exchange = ?', (symbol.upper(), exchange)).fetchone()
        if row:
            conn.close()
            return row["id"]
        aid = str(uuid.uuid4())
        conn.execute(
            'INSERT INTO assets (id, symbol, name, asset_type, exchange, currency, sector) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (aid, symbol.upper(), name or symbol.upper(), asset_type, exchange, currency, sector)
        )
        conn.commit()
        conn.close()
        return aid
    except Exception as e:
        print(f"Varlık ekleme hatası: {e}")
        return None

# ---------------------------------------------------------------------------
# Holding CRUD
# ---------------------------------------------------------------------------

def holding_ekle_veya_guncelle(portfolio_id: str, asset_id: str, quantity: float, average_cost: float = None) -> bool:
    """Pozisyonu ekler; aynı (portfolio, asset) varsa miktar ve maliyeti günceller."""
    try:
        conn = _conn()
        existing = conn.execute(
            'SELECT id FROM portfolio_holdings WHERE portfolio_id = ? AND asset_id = ?',
            (portfolio_id, asset_id)
        ).fetchone()
        now = datetime.now().isoformat()
        if existing:
            conn.execute(
                'UPDATE portfolio_holdings SET quantity = ?, average_cost = COALESCE(?, average_cost), updated_at = ? WHERE id = ?',
                (quantity, average_cost, now, existing["id"])
            )
        else:
            conn.execute(
                'INSERT INTO portfolio_holdings (id, portfolio_id, asset_id, quantity, average_cost) VALUES (?, ?, ?, ?, ?)',
                (str(uuid.uuid4()), portfolio_id, asset_id, quantity, average_cost)
            )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Holding güncelleme hatası: {e}")
        return False


def holding_listesi_getir(portfolio_id: str) -> list[dict]:
    """Portföye ait tüm pozisyonları varlık detaylarıyla getirir."""
    try:
        conn = _conn()
        rows = conn.execute('''
            SELECT ph.id, ph.quantity, ph.average_cost, ph.updated_at,
                   a.symbol, a.name, a.asset_type, a.exchange, a.currency, a.sector
            FROM portfolio_holdings ph
            JOIN assets a ON a.id = ph.asset_id
            WHERE ph.portfolio_id = ?
            ORDER BY a.symbol
        ''', (portfolio_id,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"Holding listeleme hatası: {e}")
        return []


def holding_sil(portfolio_id: str, asset_id: str) -> bool:
    """Belirtilen pozisyonu portföyden kaldırır."""
    try:
        conn = _conn()
        conn.execute(
            'DELETE FROM portfolio_holdings WHERE portfolio_id = ? AND asset_id = ?',
            (portfolio_id, asset_id)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Holding silme hatası: {e}")
        return False

# ---------------------------------------------------------------------------
# Başlangıç — tablolar yoksa oluştur
# ---------------------------------------------------------------------------
veritabani_hazirla()

