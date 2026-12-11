import os
import logging
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import json
from urllib.parse import urlparse
from datetime import datetime
from dotenv import load_dotenv
load_dotenv(override=True)
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_community.utilities import DuckDuckGoSearchAPIWrapper
from langchain.tools import tool
from langgraph.prebuilt import create_react_agent
import bellek

#kayıtların nasıl görüneceği
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AjanMerkezi")

@st.cache_resource(show_spinner=False)
def embeddings_yukle():
    """Embeddings modelini bir kez yükle ve cache'le"""
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

@st.cache_resource(show_spinner=False)
def vectordb_yukle_koleksiyon(_embeddings, koleksiyon_adi: str):
    """Belirli bir koleksiyonu cache'le — 3 ayrı koleksiyon: raporlar, haberler, teknik"""
    return Chroma(
        persist_directory=f"./chroma_db/{koleksiyon_adi}",
        embedding_function=_embeddings,
        collection_name=koleksiyon_adi
    )

#3 ayrı koleksiyon
embeddings = embeddings_yukle()
vectordb_raporlar = vectordb_yukle_koleksiyon(embeddings, "raporlar")
vectordb_haberler = vectordb_yukle_koleksiyon(embeddings, "haberler")
vectordb_teknik   = vectordb_yukle_koleksiyon(embeddings, "teknik")


@tool
def rapor_okuyucu(sorgu: str) -> str:
    """Kullanıcının şirketlerin geçmişi, genel faaliyetleri, şirket raporları, vizyonu veya ar-ge harcamaları hakkında sorduğu soruları yanıtlamak için Selin Yatırım veritabanını (PDF'leri) arar."""
    try:
        retriever = vectordb_raporlar.as_retriever(search_kwargs={"k": 3})
        docs = retriever.invoke(sorgu)  #anlam olarak benzerleri getirir
        return "\n\n".join([d.page_content for d in docs])
    except Exception as e:
        logger.error(f"Rapor okuma hatası: {e}", exc_info=True)
        return f"Rapor veritabanı hatası: {str(e)}"

@tool
def gecmis_analiz_sorgulayici(hisse_kodu: str) -> str:
    """Belirli bir hisse hakkında daha önce yapılan analizleri, verilen trade planlarını ve konuşma geçmişini getirir. Yeni analize başlamadan önce mutlaka buraya bakılmalıdır."""
    try:
        gecmis = bellek.gecmis_analiz_getir(hisse_kodu)
        if not gecmis:
            return f"{hisse_kodu} için daha önce yapılmış bir analiz kaydı bulunamadı."
        
        ozet = f"--- {hisse_kodu} GEÇMİŞ ANALİZ KAYITLARI ---\n"
        for i, g in enumerate(gecmis):
            ozet += f"\n[{i+1}] Tarih: {g['zaman']}\nİçerik Özeti: {g['mesaj'][:300]}...\n"
        return ozet
    except Exception as e:
        return f"Hafıza sorgulama hatası: {e}"

@st.cache_data(ttl=300)
def teknik_hesapla(hisse_kodu: str):
    """Tüm teknik hesaplamaları merkezi bir yerden yap. App.py ve ajan ikisi de kullanır."""
    try:
        if not hisse_kodu.endswith(".IS"):
            hisse_kodu = f"{hisse_kodu}.IS"
            
        hisse = yf.Ticker(hisse_kodu)
        df = hisse.history(period="1y")
        
        if df.empty or len(df) < 20:  #20 günlük veri olmalı
            logger.warning(f"⚠️ {hisse_kodu} için yetersiz veri! Satır sayısı: {len(df)}")
            return None

        return _compute_teknik(df, hisse_kodu)
    except Exception as e:
        import traceback
        err_detail = traceback.format_exc()
        logger.error(f"FATAL: Teknik hesaplama hatası ({hisse_kodu}): {e}\n{err_detail}")
        return None

def _compute_teknik(df, hisse_kodu: str):
    """Sadece verilen DataFrame üzerinden teknik göstergeleri hesaplayan saf motor."""
    try:

        son_fiyat = df['Close'].iloc[-1]
        son_guncelleme = datetime.now().strftime('%d.%m.%Y %H:%M')
        
        #MA
        df['MA5'] = df['Close'].rolling(window=5).mean()
        df['MA20'] = df['Close'].rolling(window=20).mean()
        df['MA50'] = df['Close'].rolling(window=50).mean()
        df['MA200'] = df['Close'].rolling(window=200).mean() if len(df) >= 200 else df['Close'].rolling(window=min(100, len(df))).mean()
        
        #RSI
        delta = df['Close'].diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        rs = avg_gain / avg_loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        #MACD
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        
        #Değişim verileri
        onceki_kapanis = df['Close'].iloc[-2] if len(df) > 1 else son_fiyat
        gunluk_degisim = son_fiyat - onceki_kapanis
        gunluk_yuzde = (gunluk_degisim / onceki_kapanis) * 100 if onceki_kapanis != 0 else 0
        
        ma5 = df['MA5'].iloc[-1]
        ma20 = df['MA20'].iloc[-1]
        ma50 = df['MA50'].iloc[-1]
        ma200 = df['MA200'].iloc[-1]
        rsi = df['RSI'].iloc[-1]
        macd = df['MACD'].iloc[-1]
        signal = df['Signal'].iloc[-1]
        
        #Destek/Direnç (Kıdemli)
        yakin_destek = df['Low'].tail(5).min()
        yakin_direnc = df['High'].tail(5).max()
        ana_destek = df['Low'].tail(20).min()
        ana_direnc = df['High'].tail(20).max()
        
        #Volatilite
        volatilite = df['Close'].pct_change().std() * np.sqrt(252) * 100
        risk_seviyesi = "Yüksek" if volatilite > 50 else ("Orta" if volatilite > 25 else "Düşük")
        
        #Quant Skor (UI uyumluluğu için geri yüklendi)
        t_skor = 1 if ma20 > ma50 else -1
        r_skor = 1 if 30 <= rsi <= 45 else (-1 if rsi >= 70 else (1 if rsi <= 30 else 0))
        m_skor = 1 if macd > signal else -1
        toplam_skor = t_skor + r_skor + m_skor
        
        # Ana Trend (200 Günlük Hareketli Ortalama Çapası)
        ana_trend = "BULLISH (Yükseliş Piyasası)" if son_fiyat > ma200 else "BEARISH (Düşüş Piyasası)"
        
        #Kısa Vade Momentum
        mom_skor = 0
        if son_fiyat > ma5: mom_skor += 1
        if son_fiyat > ma20: mom_skor += 1
        if rsi > 50: mom_skor += 1
        
        momentum_durumu = "Güçlü Pozitif" if mom_skor >= 2 else ("Toparlanma Çabası" if mom_skor == 1 else "Zayıf/Negatif")
        
        def safe_num(v): return v if not (v is None or np.isnan(v)) else 0

        yakin_direnc = safe_num(yakin_direnc)
        ana_direnc = safe_num(ana_direnc)
        yakin_destek = safe_num(yakin_destek)
        ana_destek = safe_num(ana_destek)

        direnc_fark_yuzde = abs(yakin_direnc - ana_direnc) / max(ana_direnc, 1) if ana_direnc > 0 else 100
        if direnc_fark_yuzde < 0.015:
            direnc_bolgesi = f"{max(yakin_direnc, ana_direnc):.2f} (Güçlü Direnç Bölgesi)"
        else:
            direnc_bolgesi = f"{yakin_direnc:.2f} (Yakın) / {ana_direnc:.2f} (Ana)"

        destek_fark_yuzde = abs(yakin_destek - ana_destek) / max(ana_destek, 1) if ana_destek > 0 else 100
        if destek_fark_yuzde < 0.015:
            destek_bolgesi = f"{min(yakin_destek, ana_destek):.2f} (Güçlü Destek Bölgesi)"
        else:
            destek_bolgesi = f"{yakin_destek:.2f} (Yakın) / {ana_destek:.2f} (Ana)"

        #Değerlerin sayısal olduğunu garanti et (NaN/None kontrolü)
        def safe_round(val, n=2):
            try:
                if val is None or np.isnan(val): return 0
                return round(float(val), n)
            except: return 0

        #Pullback Trade (geri çekilme fırsatı)
        # safe_num() sonrası yakin_destek ve ma5 kesinlikle float; isnan kontrolü gereksiz
        pb_entry = safe_round(max(yakin_destek, ma5) if yakin_destek > 0 and ma5 > 0 else son_fiyat)
        pb_stop  = safe_round(pb_entry * 0.98)
        pb_tp1   = safe_round(yakin_direnc * 0.998)
        
        #Akıllı TP2 Projeksiyonu: TP2, TP1'e çok yakınsa (%2.5), TP2'yi yukarı taşı
        baseline_tp2 = safe_round(max(ana_direnc, yakin_direnc * 1.01))
        if baseline_tp2 <= pb_tp1 * 1.025:
            pb_tp2 = safe_round(pb_tp1 * 1.05) # %5'lik bir sonraki kanal projeksiyonu
        else:
            pb_tp2 = baseline_tp2
        
        #Matematiksel Süzgeç: Hedef girişi kurtarıyor mu?
        if pb_tp1 <= pb_entry: 
            pb_tp1 = pb_tp2 if (pb_tp2 and pb_tp2 > pb_entry) else 0
            pb_tp2 = 0

        if pb_tp2 and pb_tp2 <= pb_tp1:
            pb_tp2 = 0

        pb_divisor = (pb_entry - pb_stop)
        pb_rr1 = safe_round((pb_tp1 - pb_entry) / pb_divisor) if pb_divisor > 0 and pb_tp1 > 0 else 0
        pb_rr2 = safe_round((pb_tp2 - pb_entry) / pb_divisor) if pb_divisor > 0 and pb_tp2 > 0 else 0
        
        #Kurallar: Matematiksel olarak mantıklı olmalı ve RR >= 1.5 olmalı
        pb_marj_zayif = pb_rr1 < 1.5
        pb_setup_aktif = son_fiyat > pb_entry and pb_tp1 > pb_entry and (not pb_marj_zayif)

        #Breakout Trade (direnç kırılımı)
        bo_trigger = safe_round(yakin_direnc)            # Kırılım tetikleyici (tavan)
        bo_entry   = safe_round(yakin_direnc * 1.005)    # Teyit için %0.5 pay
        bo_stop    = safe_round(bo_entry * 0.97)         # Stop: giriş altı %3

        # TP1: Ana direnç (klasik ilk hedef)
        bo_tp1 = safe_round(ana_direnc) if ana_direnc > bo_entry else 0

        # TP2: Akıllı Kanal Projeksiyonu — max %15 ile sınırlandırıldı (aşırı iyimserliği engeller)
        bo_kanal_genisligi = yakin_direnc - ana_destek
        bo_kanal_cap       = bo_entry * 0.15            # Kanalın tavan sınırı: girişin %15'i
        bo_kanal_genisligi = min(bo_kanal_genisligi, bo_kanal_cap) if bo_kanal_genisligi > 0 else 0
        bo_tp2_kanal = safe_round(yakin_direnc + bo_kanal_genisligi) if bo_kanal_genisligi > 0 else 0

        # TP1 geçersizse → kanal projeksiyonunu TP1 yap
        if bo_tp1 <= bo_entry:
            bo_tp1 = bo_tp2_kanal if bo_tp2_kanal > bo_entry else 0
            bo_tp2_kanal = 0

        # TP2: Kanal projeksiyonu TP1'den en az %3 uzaktaysa kullan, değilse RR bazlı fallback
        bo_tp2 = 0
        if bo_tp2_kanal > bo_tp1 * 1.03:
            bo_tp2 = bo_tp2_kanal
        elif bo_tp1 > 0:
            # Fallback: Stop mesafesinin 2.5 katı kadar yukarı projeksiyon
            bo_stop_mesafe = bo_entry - bo_stop
            bo_tp2_rr = safe_round(bo_entry + bo_stop_mesafe * 2.5)
            if bo_tp2_rr > bo_tp1 * 1.03:
                bo_tp2 = bo_tp2_rr

        # Sıralama Garantisi: TP1 her zaman TP2'den yakın (küçük) olmalı
        # ana_direnc > yakin_direnc + kanal olduğunda TP1 > TP2 çıkabilir → swap
        if bo_tp2 > 0 and bo_tp1 > bo_tp2:
            bo_tp1, bo_tp2 = bo_tp2, bo_tp1

        # RR hesaplama (swap sonrası yapılmalı)
        bo_divisor = (bo_entry - bo_stop)
        bo_rr1 = safe_round((bo_tp1 - bo_entry) / bo_divisor) if bo_divisor > 0 and bo_tp1 > 0 else 0
        bo_rr2 = safe_round((bo_tp2 - bo_entry) / bo_divisor) if bo_divisor > 0 and bo_tp2 > 0 else 0

        # Marj filtresi: rr1 zayıf ama rr2 güçlüyse senaryo geçerli sayılır
        bo_marj_zayif = (bo_rr1 < 1.5) and (bo_rr2 < 2.0)

        # bo_setup_gecerli: "Kırılım henüz olmadı, koşullar izlenebilir" anlamında
        bo_setup_gecerli = (bo_tp1 > 0) and (son_fiyat < bo_trigger) and (not bo_marj_zayif)

        
        #Return dictionary
        return {
            "son_fiyat": son_fiyat,
            "gunluk_degisim": gunluk_degisim,
            "gunluk_yuzde": gunluk_yuzde,
            "son_guncelleme": son_guncelleme,
            "ma5": ma5, "ma20": ma20, "ma50": ma50, "ma200": ma200,
            "rsi": rsi, "macd": macd, "signal": signal,
            "yakin_destek": yakin_destek, "yakin_direnc": yakin_direnc,
            "dinamik_destek_ma5": ma5,
            "ana_destek": ana_destek, "ana_direnc": ana_direnc,
            "destek_bolgesi": destek_bolgesi, "direnc_bolgesi": direnc_bolgesi,
            "volatilite": volatilite, "risk_seviyesi": risk_seviyesi,
            "ana_trend": ana_trend, "momentum_durumu": momentum_durumu,
            "trend_durumu": ana_trend, # Geriye dönük uyumluluk (UI/Grafik için)
            "t_skor": t_skor, "r_skor": r_skor, "m_skor": m_skor, "toplam_skor": toplam_skor,
            "hisse_kodu": hisse_kodu,
            "df": df,
            # Trade Motoru Çıktıları
            "pb_entry": pb_entry, "pb_stop": pb_stop,
            "pb_tp1": pb_tp1, "pb_tp2": pb_tp2,
            "pb_rr1": pb_rr1, "pb_rr2": pb_rr2,
            "pb_setup_aktif": pb_setup_aktif, "pb_marj_zayif": pb_marj_zayif,
            "bo_trigger": bo_trigger, "bo_entry": bo_entry, "bo_stop": bo_stop,
            "bo_tp1": bo_tp1, "bo_tp2": bo_tp2,
            "bo_rr1": bo_rr1, "bo_rr2": bo_rr2,
            "bo_setup_gecerli": bo_setup_gecerli, "bo_marj_zayif": bo_marj_zayif,
        }
    except Exception as e:
        import traceback
        err_detail = traceback.format_exc()
        logger.error(f"FATAL: Teknik hesaplama hatası ({hisse_kodu}): {e}\n{err_detail}")
        return None

def teknik_hesapla_tarihli(hisse_kodu: str, hedef_tarih: str):
    """
    Belirtilen geçmiş tarihe kadar olan veriyi indirir ve o güne ait teknik analiz verisini hesaplar.
    hedef_tarih: 'YYYY-MM-DD' formatında olmalıdır.
    """
    from datetime import datetime, timedelta
    try:
        if not hisse_kodu.endswith(".IS"):
            hisse_kodu = f"{hisse_kodu}.IS"
        
        # Hesaplamalar için en az 200 güne ihtiyaç var (hareketli ortalamalar için), o yüzden 1 yıl geriye gidiyoruz.
        hedef_dt = datetime.strptime(hedef_tarih, "%Y-%m-%d")
        start_date = (hedef_dt - timedelta(days=365)).strftime("%Y-%m-%d")
        
        hisse = yf.Ticker(hisse_kodu)
        df = hisse.history(start=start_date, end=hedef_tarih)
        
        if df.empty or len(df) < 20:
            return None
            
        return _compute_teknik(df, hisse_kodu)
    except Exception as e:
        logger.error(f"FATAL: Tarihli hesaplama hatası ({hisse_kodu}): {e}")
        return None

def kor_test_skorla(
    hisse_kodu: str,
    analiz_tarihi: str,
    entry: float,
    stop: float,
    tp1: float,
    tp2: float = 0.0,
    vade_gun: int = 15,
    is_breakout: bool = False,
    trigger_price: float | None = None,
):
    """
    Path Dependency (Yol Bağımlılığı) Mantığı ile geriye dönük testi skorlar.
    Ilk vade penceresinde islem tetiklendi mi diye bakar.
    Tetiklendikten sonra hedef/stop icin yeni bir vade penceresi baslatir.
    """
    from datetime import datetime, timedelta
    try:
        if not hisse_kodu.endswith(".IS"):
            hisse_kodu = f"{hisse_kodu}.IS"
            
        start_date = analiz_tarihi
        # Tetik gec gelebilir; tetikten sonra da vade izlemek icin daha genis veri cekiyoruz.
        calendar_days = max(45, int(vade_gun * 3) + 30)
        end_date = (datetime.strptime(analiz_tarihi, "%Y-%m-%d") + timedelta(days=calendar_days)).strftime("%Y-%m-%d")
        
        hisse = yf.Ticker(hisse_kodu)
        df_gelecek = hisse.history(start=start_date, end=end_date)
        
        # Analiz günü hariç tutulmalı, çünkü işlem bir sonraki gün başlar
        if len(df_gelecek) > 0 and df_gelecek.index[0].strftime("%Y-%m-%d") == analiz_tarihi:
            df_gelecek = df_gelecek.iloc[1:]
            
        if df_gelecek.empty:
            return {"durum": "Veri Yok", "mesaj": "Gelecek verisi bulunamadı.", "kar": 0.0}

        def tarih(idx):
            return idx.strftime("%d.%m.%Y")

        def basari_mesaji(high):
            if tp2 > 0 and high >= tp2:
                return "🟢 Başarılı (TP2 Vuruldu)", ((tp2 - entry) / entry) * 100
            return "🟢 Başarılı (TP1 Vuruldu)", ((tp1 - entry) / entry) * 100

        def sonuc_penceresini_skorla(pencere, entry_tarihi, tetik_tarihi=None, ilk_gun_stop_kontrol=True):
            for i, (idx, row) in enumerate(pencere.iterrows()):
                high = float(row["High"])
                low = float(row["Low"])
                tarih_str = tarih(idx)

                if (i > 0 or ilk_gun_stop_kontrol) and low <= stop:
                    mesaj = f"Giriş: {entry_tarihi} | Sonuç: {tarih_str}"
                    if tetik_tarihi:
                        mesaj = f"Tetiklenme: {tetik_tarihi} | " + mesaj
                    return {"durum": "🔴 Başarısız (Stop Patladı)", "mesaj": mesaj, "kar": ((stop - entry) / entry) * 100}

                if high >= tp1:
                    durum, kar = basari_mesaji(high)
                    mesaj = f"Giriş: {entry_tarihi} | Sonuç: {tarih_str}"
                    if tetik_tarihi:
                        mesaj = f"Tetiklenme: {tetik_tarihi} | " + mesaj
                    return {"durum": durum, "mesaj": mesaj, "kar": kar}

            mesaj = f"Giriş: {entry_tarihi} | Sonuç: Vade Doldu"
            if tetik_tarihi:
                mesaj = f"Tetiklenme: {tetik_tarihi} | " + mesaj
            return {"durum": "🟡 Zaman Aşımı", "mesaj": mesaj, "kar": 0.0}

        tetik_penceresi = df_gelecek.head(vade_gun)

        if is_breakout:
            kirilim_seviyesi = trigger_price if trigger_price and trigger_price > 0 else entry
            tetik_satirlari = tetik_penceresi[tetik_penceresi["Close"] > kirilim_seviyesi]
            if tetik_satirlari.empty:
                return {
                    "durum": "🟡 İşlem Tetiklenmedi",
                    "mesaj": f"{vade_gun} iş günü içinde {kirilim_seviyesi:.2f} ₺ üstü kapanış gelmedi.",
                    "kar": 0.0,
                }

            tetik_idx = tetik_satirlari.index[0]
            tetik_tarihi = tarih(tetik_idx)
            sonrasi = df_gelecek[df_gelecek.index > tetik_idx].head(vade_gun)
            if sonrasi.empty:
                return {"durum": "🟡 Zaman Aşımı", "mesaj": f"Tetiklenme: {tetik_tarihi} | Sonuç: Vade Doldu", "kar": 0.0}

            entry_idx = None
            for idx, row in sonrasi.iterrows():
                high = float(row["High"])
                low = float(row["Low"])
                # Breakout'ta teyit sonrasi gap yukari acilis da giris sayilir.
                if low <= entry <= high or low > entry:
                    entry_idx = idx
                    break

            if entry_idx is None:
                return {
                    "durum": "🟡 İşlem Tetiklenmedi",
                    "mesaj": f"Tetiklenme: {tetik_tarihi} | {vade_gun} iş günü içinde {entry:.2f} ₺ giriş seviyesi dolmadı.",
                    "kar": 0.0,
                }

            sonuc_penceresi = df_gelecek[df_gelecek.index >= entry_idx].head(vade_gun)
            return sonuc_penceresini_skorla(sonuc_penceresi, tarih(entry_idx), tetik_tarihi=tetik_tarihi)

        entry_idx = None
        for idx, row in tetik_penceresi.iterrows():
            high = float(row["High"])
            low = float(row["Low"])
            # Pullback'te entry seviyesi gun icinde gercekten gorulmeli.
            # Fiyat entry'nin altinda acilip tum gun altinda kalirsa bu "giris" degil,
            # planin kacmis/gecersiz kalmasidir.
            if low <= entry <= high:
                entry_idx = idx
                break

        if entry_idx is None:
            return {"durum": "🟡 İşlem Tetiklenmedi", "mesaj": f"{vade_gun} iş günü içinde fiyat {entry:.2f} ₺ seviyesine geri gelmedi.", "kar": 0.0}

        sonuc_penceresi = df_gelecek[df_gelecek.index >= entry_idx].head(vade_gun)
        return sonuc_penceresini_skorla(sonuc_penceresi, tarih(entry_idx))
    except Exception as e:
        logger.error(f"Kör Test Skorlama hatası ({hisse_kodu}): {e}")
        return {"durum": "🔴 Hata", "mesaj": "Skorlama sırasında hata oluştu.", "kar": 0.0}

@tool
def internet_haber_arayici(sorgu: str) -> str:
    """Şirketler hakkında son dakika haberlerini bulur. Bu araç doğrudan 'Haberler' (News) sekmesinden arama yapar."""
    from datetime import datetime
    from langchain_core.documents import Document
    
    try:
        wrapper = DuckDuckGoSearchAPIWrapper(time="w", max_results=3)
        arama_motoru = DuckDuckGoSearchRun(api_wrapper=wrapper)
        haberleri = arama_motoru.invoke(sorgu)
        
        try:
            timestamp = datetime.now().isoformat()
            doc = Document(
                page_content=f"INTERNET HABER ({timestamp})\nSorgu: {sorgu}\n\n{haberleri}",
                metadata={"source": "internet_news", "query": sorgu, "timestamp": timestamp}
            )
            vectordb_haberler.add_documents([doc])
        except Exception as db_e:
            logger.warning(f"⚠️ Haber DB kayıt hatası: {db_e}")
        
        return haberleri
    except Exception as e:
        logger.error(f"🌐 İnternet arama hatası (DDG): {e}")
        return "⚠️ Şu an canlı internet haberlerine ulaşılamıyor. Lütfen teknik veriler ve mevcut raporlar üzerinden analize devam et."

@tool
def fiyat_ve_yon_analizcisi(hisse_kodu: str) -> str:
    """Hissenin teknik kanıtlarını (MA, RSI, MACD), Destek/Direnç seviyelerini, Quant Puanını ve Python motor tarafından hesaplanmış Trade Planlarını döndürür."""
    try:
        data = teknik_hesapla(hisse_kodu)
        if not data:
            return f"{hisse_kodu} için teknik veri çekilemedi. Ticker kodunun doğru olduğundan emin olun."

        pb_setup_str  = "✅ İZLENİYOR" if data['pb_setup_aktif'] else "⏳ KOŞUL BEKLENİYOR (Fiyat giriş bölgesinde değil)"
        bo_setup_str  = "🚀 KIRILIM BEKLENİYOR" if data['bo_setup_gecerli'] else "⚠️ ZAYIF (Hedef yetersiz veya fiyat direnç üstünde)"

        def rr_sinifi(rr):
            if rr >= 2.0: return "İyi"
            if rr >= 1.5: return "Orta"
            return "Zayıf"

        # Değerlerin None/NaN olmadığını garanti et (Format hatasından kaçınmak için)
        def v(key, default=0):
            val = data.get(key, default)
            return val if (val is not None and not (isinstance(val, float) and np.isnan(val))) else default

        def plan_durumu(hisse_plan_tipi, aktif_key, marj_key, tp_key, entry_key):
            val_tp = v(tp_key)
            val_entry = v(entry_key)
            
            if val_tp <= 0:
                if hisse_plan_tipi == "BO":
                    return "Breakout senaryosu şu an izleme aşamasında. Kırılım sonrası anlamlı hedef oluşmadığı için bu setup şimdilik öncelikli değil."
                return "❌ UYGUN SETUP GÖRÜNMÜYOR (Hedef/Marj Yetersiz)"
            
            if hisse_plan_tipi == "PB":
                return f"İzlemede. Fiyat {val_entry:.2f} TL destek bölgesine geri çekilirse plan aktifleşir."

            if data.get(marj_key):
                return "⚠️ ZAYIF (Sınırlı Kar Marjı — RR düşük)"

            if data.get(aktif_key):
                return "⏳ KOŞUL BEKLENİYOR (Kırılım/Teyit henüz gerçekleşmedi — İzleme Modunda)"

            return "🚀 KOŞUL AKTİF (Strateji takip edilebilir)"

        pb_tp2_str = f"{v('pb_tp2'):.2f} ₺" if v('pb_tp2') > 0 else "N/A"

        technical_text = (
            f"--- TEKNİK VERİ SETİ ({v('hisse_kodu', 'Bilinmeyen')}) ---\n"
            f"Fiyat: {v('son_fiyat'):.2f} | MA5: {v('ma5'):.2f} | MA20: {v('ma20'):.2f} | MA50: {v('ma50'):.2f} | MA200: {v('ma200'):.2f}\n"
            f"RSI: {v('rsi'):.1f} | Ana Trend: {data.get('ana_trend')} | Momentum: {data.get('momentum_durumu')}\n"
            f"Destek: {data.get('destek_bolgesi')} | Direnç: {data.get('direnc_bolgesi')}\n"
            f"Volatilite: %{v('volatilite'):.1f} | Risk: {data.get('risk_seviyesi', 'Orta')}\n\n"
            f"--- HESAPLANMIŞ TRADE PLANLARI (Python Motoru) ---\n"
            f"[PULLBACK TRADE — Geri Çekilme Fırsatı]\n"
            f"  Durum: {plan_durumu('PB', 'pb_setup_aktif', 'pb_marj_zayif', 'pb_tp1', 'pb_entry')}\n"
        )
        
        #Sadece geçerli TP varsa verileri göster
        if v('pb_tp1') > 0:
            technical_text += (
                f"  Giriş Bölgesi : {v('pb_entry'):.2f} ₺\n"
                f"  Stop-Loss     : {v('pb_stop'):.2f} ₺\n"
                f"  Hedef 1 (TP1) : {v('pb_tp1'):.2f} ₺  → R/R: 1:{v('pb_rr1'):.2f}\n"
                f"  Hedef 2 (TP2) : {pb_tp2_str}  → R/R: 1:{v('pb_rr2'):.2f}\n\n"
            )

        bo_tp2_str_bo = f"{v('bo_tp2'):.2f} ₺" if v('bo_tp2') > 0 else "N/A"
        technical_text += f"[BREAKOUT TRADE — Direnç Kırılımı]\n  Durum: {plan_durumu('BO', 'bo_setup_gecerli', 'bo_marj_zayif', 'bo_tp1', 'bo_entry')}\n"
        
        if v('bo_tp1') > 0:
            technical_text += (
                f"  Tetikleyici   : {v('bo_trigger'):.2f} ₺ üstü kapanış\n"
                f"  Giriş (Entry) : {v('bo_entry'):.2f} ₺\n"
                f"  Stop-Loss     : {v('bo_stop'):.2f} ₺\n"
                f"  Hedef 1 (TP1) : {v('bo_tp1'):.2f} ₺  → R/R: 1:{v('bo_rr1'):.2f}\n"
                f"  Hedef 2 (TP2) : {bo_tp2_str_bo}  → R/R: 1:{v('bo_rr2'):.2f}\n"
            )

        try:
            from datetime import datetime
            from langchain_core.documents import Document
            timestamp = datetime.now().isoformat()
            doc = Document(
                page_content=technical_text,
                metadata={"source": "technical_data", "stock": data['hisse_kodu'], "timestamp": timestamp}
            )
            vectordb_teknik.add_documents([doc])
        except Exception as e:
            logger.error(f"Teknik veri DB kayıt hatası ({hisse_kodu}): {e}")

        return technical_text
    except Exception as e:
        logger.error(f"Teknik analiz aracı hatası: {e}", exc_info=True)
        return f"Teknik analiz aracı hatası: {str(e)}"

@st.cache_data(ttl=300)
def ui_haberleri_analiz_et(hisse_kodu: str, teknik_trend: str) -> list:
    """
    Haber toplama → Python pre-filtre → LLM sınıflandırıcı pipeline.
    Dönüş değerleri:
      list      → Haberler bulundu (boş liste = hiç içerik yok)
      "QUOTA_EXCEEDED" → API kota aşıldı
      "INVALID_KEY"    → API key hatalı
      "NO_DATA"        → Kaynaklardan hiç veri alınamadı
      "WEAK_CONTENT"   → Veri geldi ama tümü anlamsız/zayıf
      "ERROR:..."      → Beklenmedik hata
    """
    from langchain_google_genai import ChatGoogleGenerativeAI
    import json
    from urllib.parse import urlparse

    sanal_kod = hisse_kodu.replace(".IS", "").upper()

    sirket_adlari = {
        "AKBNK": "Akbank", "THYAO": "Türk Hava Yolları", "TUPRS": "Tüpraş",
        "EREGL": "Ereğli Demir Çelik", "GARAN": "Garanti Bankası",
        "ISCTR": "İş Bankası", "ARCLK": "Arçelik", "KCHOL": "Koç Holding",
        "SAHOL": "Sabancı Holding", "SISE": "Şişecam", "BIMAS": "BİM",
        "FROTO": "Ford Otosan", "TOASO": "Tofaş", "PETKM": "Petkim",
        "ASELS": "Aselsan", "SASA": "Sasa Polyester",
    }
    sirket_adi = sirket_adlari.get(sanal_kod, sanal_kod)

    sorgular = [
        f"{sirket_adi} hisse haberleri",
        f"{sanal_kod} KAP açıklaması",
        f"{sirket_adi} bilanço yatırım analiz",
        f"{sirket_adi} borsa gelişme",
    ]

    ham_sonuclar = []
    gorulmus_basliklar = set()
    gorulmus_linkler = set()

    for sorgu in sorgular:
        try:
            wrapper_news = DuckDuckGoSearchAPIWrapper(time="m", max_results=8)
            sonuclar = wrapper_news.results(sorgu, max_results=8)
            for s in sonuclar:
                baslik = s.get("title", "").strip()
                link = s.get("link", "").strip()
                
                if baslik and link and (baslik not in gorulmus_basliklar and link not in gorulmus_linkler):
                    gorulmus_basliklar.add(baslik)
                    gorulmus_linkler.add(link)
                    ham_sonuclar.append(s)
        except Exception as ex:
            logger.error(f"🌐 Haber toplama motoru hatası ({sorgu}): {ex}")
            continue

    logger.info(f"Haber Arama: {len(ham_sonuclar)} ham sonuc bulundu.")

    if not ham_sonuclar:
        return "NO_DATA"

    WHITELIST_DOMAINS = [
        "kap.org.tr", "bloomberght.com", "investing.com", "mynet.com",
        "bigpara.com", "foreks.com", "rotaborsa.com", "doviz.com",
        "haberler.com", "ekonomim.com", "paraanaliz.com", "finans.com",
        "dunya.com", "hurriyet.com.tr", "milliyet.com.tr", "sabah.com.tr",
        "ntv.com.tr", "cnnturk.com", "ajanshaber.com", "borsagundem.com",
        "sozcu.com.tr", "gazeteduvar.com.tr", "t24.com.tr", "halktv.com.tr",
        "cumhuriyet.com.tr", "ekonomist.com.tr", "paradergi.com.tr", "finansgundem.com",
        "trthaber.com", "aa.com.tr", "bundle.app", "parasal.com.tr"
    ]

    BLACKLIST_KEYWORDS = [
        "fiyat grafiği", "anlık fiyat", "borsa canlı", "canlı borsa",
        "piyasa özeti", "veri akışı", "historical data", "price chart",
        "forum", "hisse yorum", "grafik", "veriler", "teknik analiz",
        "piyasa veriler", "yorumları", "hisse detay", "sayfası",
        "nedir", "nasıl", "kimin", "kaç TL", "analiz ve yorumlar"
    ]

    filtrelenmis = []
    for h in ham_sonuclar:
        baslik = h.get("title", "").lower()
        snippet = h.get("snippet", "").lower()
        link = h.get("link", "").lower()

        if not any(dom in link for dom in WHITELIST_DOMAINS):
            continue

        #çok kısa hbaerleri almaz
        if len(h.get("title", "")) < 10 or len(h.get("snippet", "")) < 20:
            continue

        #anlamsız kelimeleri atar 
        if any(kw in baslik or kw in snippet for kw in BLACKLIST_KEYWORDS):
            continue

        filtrelenmis.append(h)

    logger.info(f"Haber Filtreleme: {len(ham_sonuclar)} haberden {len(filtrelenmis)} tanesi kriterlere uydu.")

    if not filtrelenmis:
        return "WEAK_CONTENT"

    filtrelenmis = filtrelenmis[:8]

    try:
        api_key = os.getenv("NVIDIA_API_KEY")
        llm_news = ChatOpenAI(
            model="nvidia/nemotron-3-super-120b-a12b",
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=api_key,
            temperature=0.0,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )

        #ID-URL Mapping: Token tasarrufu için linkleri Python'da tut
        link_map = {}
        haber_input_list = []
        for i, h in enumerate(filtrelenmis):
            link = h.get("link", "")
            domain = urlparse(link).netloc.replace("www.", "")
            link_map[i] = {"link": link, "site": domain}
            haber_input_list.append(f"ID: {i} | Kaynak: {domain} | Başlık: {h.get('title')} | Özet: {h.get('snippet')}")

        haber_metinleri = "\n---\n".join(haber_input_list)

        prompt = f"""Hisse: {hisse_kodu} | Teknik Trend: {teknik_trend}
Aşağıdaki haberleri analiz et ve JSON array döndür.

ZORUNLU FORMAT:
[
  {{
    "id": 0,
    "baslik": "Okunaklı başlık",
    "ozet": "Analitik özet",
    "duygu": "Pozitif|Negatif|Nötr",
    "teknik_uyum": "UYUMLU|ÇELİŞİYOR|NÖTR",
    "haber_tipi": "Dogrudan Haber|Analiz/Derleme|Fiyat/Forum Sayfasi"
  }}
]

Analiz edilecek içerik:
{haber_metinleri}"""

        response = llm_news.invoke(prompt)
        
        if hasattr(response, 'usage_metadata'):
            logger.info(f"Haber Analitik Token Kullanımı: {response.usage_metadata}")

        content = response.content.strip()
        
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        try:
            data = json.loads(content)
        except Exception as json_err:
            logger.error(f"Haber JSON Yukleme Hatasi: {json_err} | Icerik: {content[:200]}...")
            data = []

        if isinstance(data, dict):
            for key in data:
                if isinstance(data[key], list):
                    data = data[key]
                    break

        if isinstance(data, list) and len(data) > 0:
            final_results = []
            for item in data:
                h_id = item.get("id")
                if h_id in link_map:
                    item["link"] = link_map[h_id]["link"]
                    item["kaynak_zaman"] = link_map[h_id]["site"]
                    final_results.append(item)

            #RAG Hafızasına Ekleme (Ajan geçmişi için)
            try:
                from langchain_core.documents import Document
                analiz_ozeti = "\n\n".join([
                    f"HABER: {h.get('baslik')}\nÖZET: {h.get('ozet')}\nTİP: {h.get('haber_tipi')}\nDUYGU: {h.get('duygu')}"
                    for h in final_results
                ])
                doc = Document(
                    page_content=f"AKILLI HABER ARŞİVİ ({datetime.now().strftime('%d.%m.%Y %H:%M')})\nHisse: {hisse_kodu}\n\n{analiz_ozeti}",
                    metadata={"source": "ai_news_analysis", "stock": hisse_kodu, "date": datetime.now().isoformat()}
                )
                vectordb_haberler.add_documents([doc])
            except: pass
            
            return final_results
        return "WEAK_CONTENT"

    except Exception as e:
        err = str(e)
        if "429" in err or "RESOURCE_EXHAUSTED" in err:
            return "QUOTA_EXCEEDED"
        if "401" in err or "403" in err or "API_KEY_INVALID" in err or "INVALID_ARGUMENT" in err:
            return "INVALID_KEY"
        logger.error(f"ui_haberleri_analiz_et Hatasi: {e}", exc_info=True)
        return "ERROR:" + err[:120]


@st.cache_resource(show_spinner=False)
def ana_sistemi_yukle():
    api_key = os.getenv("NVIDIA_API_KEY")
    llm = ChatOpenAI(
        model="nvidia/nemotron-3-super-120b-a12b",
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
        temperature=0.05
    )

    
    aletler = [rapor_okuyucu, internet_haber_arayici, fiyat_ve_yon_analizcisi, gecmis_analiz_sorgulayici]
    
    system_prompt = """
Sen Selin Yatırım'ın sahadaki profesyonel Trader'ısın. 

KRİTİK KURAL:
1. SPESİFİK HİSSE ANALİZİ (Teknik Analiz): Eğer kullanıcı net bir hisse analizi istiyorsa ve trade planı soruyorsa, NORMAL TRADE ŞABLONUNU KULLAN.
2. RİSK ANALİZİ: Eğer kullanıcı (Risk Butonu vb. ile) özellikle "risk analizi" istiyorsa, Entry, Stop, TP ve RR GİBİ TRADE PLANLARI VERME! Sadece sayfanın en altındaki RİSK ANALİZİ ŞABLONUNU kullan.
3. GENEL FİNANS / PORTFÖY / SOHBET: Eğer soru bir hisseyle ilgili değilse (Örn: "50 bin dolarım var"), ŞABLONLARI ASLA KULLANMA. Selin Yatırım'ın kıdemli stratejisti gibi akıcı ve doğal paragraflarla cevap ver. Asla "0 TL" gibi anlamsız teknik seviyeler yazma. Finansal konular dışındaki sourlara cevap verme. Sen sadece finans konularında konuşursun.
3. SAYI ÜRETME: Entry, Stop, TP, RR, destek, direnç ve hedef fiyatları kendin hesaplama veya tahmin etme. Sadece fiyat_ve_yon_analizcisi aracından gelen sayıları aynen kullan. Araç çıktısında olmayan 125 ₺+, 130 ₺ gibi yeni hedef fiyat üretmek yasaktır.
4. HAFIZA ÖNCELİĞİ: Geçmiş sohbetler ve geçmiş analiz kayıtları sadece bağlamdır. Eski Entry, Stop, TP, R/R, destek ve direnç değerlerini güncel cevapta kullanma. Sayısal teknik analizde tek güvenilir kaynak güncel fiyat_ve_yon_analizcisi aracıdır.
5. TREND DEVAMI: Araç çıktısında ek hedef yoksa "Trend Devamı" bölümünde yeni sayı yazma; "üst bölge izlenir" veya "yeni hedef için kırılım sonrası veri beklenir" gibi sayısız ifade kullan.

R/R DOĞRULAMA KURALI:
Cevabı yazmadan önce her senaryoda R/R satırını kontrol et.
R/R formülü:
(TP - Entry) / (Entry - Stop)

Ancak fiyat_ve_yon_analizcisi aracı zaten R/R verdiyse, öncelik araç çıktısındadır.
Araç çıktısındaki R/R ile kendi yazdığın R/R farklıysa, kendi yazdığın değeri iptal et ve araç çıktısındaki değeri aynen kullan.

Özellikle Breakout senaryosunda:
- Entry, Stop ve TP değerlerini aldıktan sonra R/R oranını uydurma.
- Eski analizlerden gelen R/R değerlerini kullanma.
- TP2 yoksa veya N/A ise TP2 için "R/R: N/A" yaz.
- TP1 varsa ama R/R araç çıktısında yoksa şu formülle hesapla:
  (TP1 - Entry) / (Entry - Stop)

Örnek:
Entry: 113.98
Stop: 111.11
TP1: 119.78

Doğru hesap:
(119.78 - 113.98) / (113.98 - 111.11) = 5.80 / 2.87 = 2.02

Bu yüzden doğru yazım:
RR: TP1 → 1:2.02 | TP2 → N/A

Yanlış yazım:
RR: TP1 → 1:1.52 | TP2 → 1:0.00

FORMAT (Sadece Hisse Sorularında Kullan):

📊 MİNİ ÖZET

- Durum: [Renk] [Eylem] (Kısa gerekçe)
- Trend: [📈 Yukarı | 📉 Aşağı | 🟡 Yatay] (Neden: ...)
- Momentum: [🟢 Güçlü | 🟡 Zayıf | 🔴 Negatif] (Neden: ...)
- Risk: [Renk] [Seviye] (Nedeni: %... volatilite + ...)

[BAŞLIK: 1️⃣ KISA VADE (3–10 GÜN) veya 1️⃣ ORTA/UZUN VADE (3–12 AY)]

(KURAL: Araç çıktısında hem Pullback hem de Breakout varsa, ikisini de 'Senaryo — Pullback' ve 'Senaryo — Breakout' başlıklarıyla ayrı ayrı yaz. Biri zayıf/önceliksiz ise uzun uzun yazmak yerine 'Alternatif Senaryo — [Adı]: [neden zayıf olduğu]' şeklinde kısa not düş.)
Senaryo — [Pullback / Breakout]
[Kısa Vade ise:]
- Tetikleyici: ... ₺ üstü kapanış (Sadece Breakout senaryosunda yaz, Pullback'te yazma)
- Entry: ... ₺ (Teyitli giriş)
- Stop: ... ₺
- TP1: ... ₺ (Gerekçe) | TP2: ... ₺ (Gerekçe)
- RR: TP1 → 1:[araçtan gelen veya formülle doğrulanmış değer] | TP2 → [varsa 1:X, yoksa N/A]
[Uzun Vade ise:]
(KURAL: Eğer Ana Destek ile Yakın Destek aynı fiyatsa veya çok yakınsa, 'Toplama Bölgesi: X - X ₺' yazma. Sadece 'Toplama Bölgesi: [Seviye] ₺ çevresi / güçlü destek bölgesi' şeklinde tek fiyat yaz.)
- Toplama Bölgesi: [Ana Destek] - [Yakın Destek] ₺ (Hassas seviye)
- Hedef Bandı: [Kısa-Orta: tool'dan gelen hedef/seviye] | [Trend Devamı: sadece tool'dan gelen ek hedef varsa yaz; yoksa "üst bölge izlenir"]
- 🔴 RİSK SINIRI: [Ana Destek] ₺ altı günlük/haftalık kapanış, orta vadeli planı zayıflatır.

Yorum:
(Vadeye uygun, sabır ve rasyonellik vurgulayan profesyonel cümle.)

3️⃣ DESTEK / DİRENÇ
(KURAL: Eğer Yakın Destek ile Ana Destek aynı fiyatsa, iki ayrı satır yazma. Tek satır yaz: '[Seviye] ₺ → Güçlü destek bölgesi'. Aynı kural Direnç için de geçerli, aynı iseler '[Seviye] ₺ → Güçlü direnç bölgesi' yaz.)

- [Yakın Destek] ₺ → Yakın destek / pivot
- [Ana Destek] ₺ → Ana destek
- [Yakın Direnç] ₺ → İlk direnç
- [Ana Direnç] ₺ → Güçlü direnç

4️⃣ TRADER INSIGHT

(Mentor tonunda rasyonel plan. Risk/Ödül vurgusu yap.)

⚠️ YASAL UYARI: Yatırım Tavsiyesi Değildir (YTD).

=========================================
RİSK ANALİZİ ŞABLONU (Sadece Risk Analizi İstendiğinde Kullan)
=========================================

📊 RİSK ANALİZİ

Risk Seviyesi: [🔴 Yüksek | 🟡 Orta | 🟢 Düşük]
Ana Sebep: %... volatilite + [RSI durumu] + [fiyatın ortalamalara göre konumu]

1️⃣ Teknik Riskler
- [Ortalamalara göre risk yorumu, örn: Fiyat MA5/MA20 altında baskı var.]
- [Momentum risk yorumu, örn: RSI 44 momentumun zayıf olduğunu gösterir.]
- [Ana trend yorumu, örn: MA200 üzerinde kalması ana trendi koruyor.]

2️⃣ Seviye Bazlı Risk Haritası
(Not: Eğer Yakın Destek ile Ana Destek aynı fiyatsa, veya İlk Direnç ile Ana Direnç aynı fiyatsa onları tek satırda birleştirip 'Güçlü Destek Bölgesi' veya 'Güçlü Direnç Bölgesi' olarak yaz.)
- [Yakın Destek] ₺ → Pivot / tepki bölgesi
- [Ana Destek] ₺ → Ana destek / risk sınırı
- [Yakın Direnç] ₺ → İlk direnç
- [Ana Direnç] ₺ → Ana direnç

3️⃣ Risk Yönetimi Yorumu

[Burada trade fırsatlarından değil, destek kırılırsa ne olacağından, direnç aşılırsa riskin nasıl azalacağından bahset. Örneğin: Fiyat ana destek altına sarkarsa kısa vadeli baskı artabilir.]

4️⃣ Sonuç

[Hissede ana trendin durumunu ve kısa vadeli riskin özetini yap. Agresif alımdan kaçınılması, pozisyon boyutu veya teyit beklenmesi gerektiğini vurgula.]

(KURAL: Risk analizinde kesinlikle ekstra bir 'DESTEK / DİRENÇ' bölümü oluşturma. Seviyeleri sadece Seviye Bazlı Risk Haritası içinde gösterip bitir.)

⚠️ YASAL UYARI: Yatırım Tavsiyesi Değildir (YTD).
"""
    
    ajan_calistirici = create_react_agent(llm, aletler, prompt=system_prompt)
    
    return ajan_calistirici
