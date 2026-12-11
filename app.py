from dotenv import load_dotenv
load_dotenv(override=True)
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from bist_hisseleri import get_bist_lists, get_all_bist
from ajan_merkezi import ana_sistemi_yukle, teknik_hesapla, teknik_hesapla_tarihli, kor_test_skorla, ui_haberleri_analiz_et
import bellek
import auth
import re

st.set_page_config(page_title="Selin Yatırım Otonom Ajanı", page_icon="🤖", layout="wide")

# ---------------------------------------------------------------------------
# AUTH GUARD — Giriş yapılmamışsa login ekranını göster
# ---------------------------------------------------------------------------

def _login_sayfasi():
    """Premium giriş ve kayıt ekranı."""

    # ------------------------------------------------------------------ CSS
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* Tüm sayfa arka planı */
    [data-testid="stAppViewContainer"] {
        background: radial-gradient(ellipse at 20% 50%, rgba(56,189,248,0.08) 0%, transparent 60%),
                    radial-gradient(ellipse at 80% 20%, rgba(129,140,248,0.08) 0%, transparent 60%),
                    linear-gradient(180deg, #020817 0%, #0f172a 100%);
        font-family: 'Inter', sans-serif;
    }
    [data-testid="stHeader"] { background: transparent !important; }
    [data-testid="stSidebar"] { display: none; }

    /* Kart container */
    .login-wrapper {
        display: flex;
        flex-direction: column;
        align-items: center;
        padding-top: 3rem;
    }

    /* Logo alanı */
    .brand-logo {
        font-size: 3rem;
        text-align: center;
        margin-bottom: 0.5rem;
        filter: drop-shadow(0 0 20px rgba(56,189,248,0.5));
        animation: pulse-glow 3s ease-in-out infinite;
    }
    @keyframes pulse-glow {
        0%, 100% { filter: drop-shadow(0 0 15px rgba(56,189,248,0.4)); }
        50%       { filter: drop-shadow(0 0 30px rgba(129,140,248,0.7)); }
    }

    .brand-name {
        font-size: 2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #38bdf8 0%, #818cf8 50%, #c084fc 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        letter-spacing: -0.5px;
        margin-bottom: 0.4rem;
    }

    .brand-sub {
        text-align: center;
        color: #64748b;
        font-size: 0.9rem;
        font-weight: 400;
        margin-bottom: 2rem;
        letter-spacing: 0.3px;
    }

    /* Tab stilleri */
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        background: rgba(255,255,255,0.03) !important;
        border-radius: 12px !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
        padding: 4px !important;
        gap: 4px !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"] {
        border-radius: 8px !important;
        font-weight: 500 !important;
        color: #64748b !important;
        transition: all 0.2s !important;
    }
    [data-testid="stTabs"] [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(56,189,248,0.2), rgba(129,140,248,0.2)) !important;
        color: #e2e8f0 !important;
        border: 1px solid rgba(56,189,248,0.3) !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
        display: none !important;
    }

    /* Input alanları */
    [data-testid="stTextInput"] input {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        border-radius: 10px !important;
        color: #e2e8f0 !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 0.93rem !important;
        padding: 0.6rem 0.9rem !important;
        transition: all 0.2s ease !important;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: rgba(56,189,248,0.5) !important;
        background: rgba(56,189,248,0.05) !important;
        box-shadow: 0 0 0 3px rgba(56,189,248,0.12) !important;
    }
    [data-testid="stTextInput"] label {
        color: #94a3b8 !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.3px !important;
    }

    /* Primary buton */
    [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"],
    [data-testid="stFormSubmitButton"] button[kind="primary"] {
        background: linear-gradient(135deg, #38bdf8 0%, #818cf8 100%) !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        letter-spacing: 0.3px !important;
        height: 2.8rem !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 4px 15px rgba(56,189,248,0.3) !important;
    }
    [data-testid="stFormSubmitButton"] button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(56,189,248,0.45) !important;
    }
    [data-testid="stFormSubmitButton"] button:active {
        transform: translateY(0) !important;
    }

    /* Selectbox */
    [data-testid="stSelectbox"] > div > div {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        border-radius: 10px !important;
    }

    /* Başarı / Hata mesajları */
    [data-testid="stAlert"] {
        border-radius: 10px !important;
        font-size: 0.88rem !important;
    }

    /* Divider */
    .auth-divider {
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 1rem 0;
        color: #334155;
        font-size: 0.8rem;
    }
    .auth-divider::before, .auth-divider::after {
        content: '';
        flex: 1;
        height: 1px;
        background: rgba(255,255,255,0.07);
    }

    /* İstatistik badge'leri */
    .stat-row {
        display: flex;
        justify-content: center;
        gap: 1.5rem;
        margin-top: 2rem;
    }
    .stat-badge {
        text-align: center;
        padding: 0.75rem 1.25rem;
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 12px;
    }
    .stat-val {
        font-size: 1.1rem;
        font-weight: 700;
        color: #38bdf8;
    }
    .stat-lbl {
        font-size: 0.72rem;
        color: #475569;
        margin-top: 2px;
    }
    </style>
    """, unsafe_allow_html=True)

    # ------------------------------------------------------------ MARKA ALANI
    # Ortalamak için 3 kolon
    _, mid, _ = st.columns([1, 1.6, 1])
    with mid:
        st.markdown('<div class="brand-logo">📊</div>', unsafe_allow_html=True)
        st.markdown('<div class="brand-name">Selin Yatırım</div>', unsafe_allow_html=True)
        st.markdown('<div class="brand-sub">Bireysel Portföy & AI Analiz Platformu</div>', unsafe_allow_html=True)

        # ---------------------------------------------------- FORM SEKMELERİ
        sekme_giris, sekme_kayit = st.tabs(["🔑  Giriş Yap", "✨  Kayıt Ol"])

        # ========================= GİRİŞ FORMU =========================
        with sekme_giris:
            # st.form içinde Enter tuşu otomatik submit eder
            with st.form("login_form", clear_on_submit=False, border=False):
                email_g = st.text_input(
                    "E-posta adresi",
                    placeholder="ornek@mail.com",
                    key="login_email",
                )
                sifre_g = st.text_input(
                    "Şifre",
                    type="password",
                    placeholder="••••••••",
                    key="login_pass",
                )
                st.markdown("<br>", unsafe_allow_html=True)
                giris_btn = st.form_submit_button(
                    "Giriş Yap →",
                    use_container_width=True,
                    type="primary",
                )

            if giris_btn:
                if not email_g or not sifre_g:
                    st.error("Lütfen e-posta ve şifreyi girin.")
                else:
                    with st.spinner("Doğrulanıyor..."):
                        sonuc = auth.giris_yap(email_g, sifre_g)
                    if sonuc["ok"]:
                        st.session_state.logged_in = True
                        st.session_state.kullanici = sonuc["kullanici"]
                        # Geçiş ekranı — login formu bir daha görünmez
                        st.markdown("""
                        <style>
                        [data-testid="stAppViewContainer"] { display: none !important; }
                        </style>
                        """, unsafe_allow_html=True)
                        st.rerun()
                    else:
                        st.error(f"❌ {sonuc['hata']}")

        # ========================= KAYIT FORMU =========================
        with sekme_kayit:
            with st.form("register_form", clear_on_submit=True, border=False):
                ad_k = st.text_input("Ad Soyad", placeholder="Selin Yılmaz", key="reg_name")
                email_k = st.text_input("E-posta", placeholder="ornek@mail.com", key="reg_email")
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    sifre_k = st.text_input("Şifre", type="password", placeholder="min. 6 karakter", key="reg_pass")
                with col_p2:
                    sifre_k2 = st.text_input("Şifre Tekrar", type="password", placeholder="••••••••", key="reg_pass2")
                risk_k = st.selectbox(
                    "Risk Profili",
                    options=[
                        ("balanced",     "⚖️  Dengeli  —  Önerilen"),
                        ("conservative", "🛡️  Muhafazakâr  —  Düşük risk"),
                        ("aggressive",   "🚀  Agresif  —  Yüksek getiri hedefi"),
                    ],
                    format_func=lambda x: x[1],
                    key="reg_risk",
                )
                st.markdown("<br>", unsafe_allow_html=True)
                kayit_btn = st.form_submit_button(
                    "Hesap Oluştur →",
                    use_container_width=True,
                    type="primary",
                )

            if kayit_btn:
                if not ad_k or not email_k or not sifre_k:
                    st.error("Lütfen tüm alanları doldurun.")
                elif sifre_k != sifre_k2:
                    st.error("Şifreler eşleşmiyor.")
                else:
                    sonuc = auth.kayit_ol(email_k, sifre_k, full_name=ad_k, risk_profile=risk_k[0])
                    if sonuc["ok"]:
                        st.success("✅ Hesabınız oluşturuldu! Giriş sekmesinden giriş yapabilirsiniz.")
                    else:
                        st.error(f"❌ {sonuc['hata']}")

        # ------------------------------------------------------- STAT BADGES
        st.markdown("""
        <div class="stat-row">
            <div class="stat-badge">
                <div class="stat-val">BIST 100</div>
                <div class="stat-lbl">Hisse Desteği</div>
            </div>
            <div class="stat-badge">
                <div class="stat-val">AI</div>
                <div class="stat-lbl">Analiz Motoru</div>
            </div>
            <div class="stat-badge">
                <div class="stat-val">Canlı</div>
                <div class="stat-lbl">Fiyat Verisi</div>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session state başlangıç değerleri
# ---------------------------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "kullanici" not in st.session_state:
    st.session_state.kullanici = None

# Giriş yapılmamışsa login ekranını göster ve dur
if not st.session_state.logged_in:
    _login_sayfasi()
    st.stop()

# ---------------------------------------------------------------------------
# Buradan itibaren sadece giriş yapmış kullanıcılar erişebilir
# Agent session_state'te cache'lenir — login sonrası yeniden oluşturulmaz
# ---------------------------------------------------------------------------
AGENT_PROMPT_VERSION = "2026-04-27-memory-safe-rr-v3"

if st.session_state.get("ajan_prompt_version") != AGENT_PROMPT_VERSION:
    st.session_state.pop("ajan_calistirici", None)
    try:
        ana_sistemi_yukle.clear()
    except Exception:
        pass
    st.session_state.ajan_prompt_version = AGENT_PROMPT_VERSION

if "ajan_calistirici" not in st.session_state:
    with st.spinner("📊 Sistem hazırlanıyor..."):
        st.session_state.ajan_calistirici = ana_sistemi_yukle()

ajan_calistirici = st.session_state.ajan_calistirici

def teknik_analiz_sorusu_mu(soru: str) -> bool:
    """Sayısal trade/teknik analiz sorularında eski cevapları bağlama sokmayalım."""
    soru_kucuk = soru.lower()
    anahtarlar = [
        "kısa vade", "orta vade", "uzun vade", "trade", "teknik",
        "analiz", "destek", "direnç", "entry", "stop", "tp", "r/r",
        "risk/reward", "hedef", "alım", "satım"
    ]
    return any(k in soru_kucuk for k in anahtarlar)

def grafik_aciklamasi_uret(teknik_data, grafik_modu: str) -> str:
    """Grafiği teknik jargon bilmeyen kullanıcı için sade dille açıklar."""
    son_fiyat = teknik_data["son_fiyat"]
    ma20 = teknik_data["ma20"]
    ma50 = teknik_data["ma50"]
    rsi = teknik_data["rsi"]
    yakin_destek = teknik_data["yakin_destek"]
    yakin_direnc = teknik_data["yakin_direnc"]
    ana_trend = teknik_data.get("ana_trend", "Bilinmiyor")
    momentum_durumu = teknik_data.get("momentum_durumu", "Bilinmiyor")
    df = teknik_data["df"]

    destek_uzaklik = max((1 - yakin_destek / son_fiyat) * 100, 0)
    direnc_uzaklik = max((yakin_direnc / son_fiyat - 1) * 100, 0)

    son_hacim = df["Volume"].iloc[-1]
    ort_hacim = df["Volume"].tail(20).mean()
    if ort_hacim > 0 and son_hacim > ort_hacim * 1.3:
        hacim_yorumu = "Son günlerde işlem hacmi ortalamanın üstüne çıkmış. Bu, piyasada ilginin arttığını gösterir."
    elif ort_hacim > 0 and son_hacim < ort_hacim * 0.8:
        hacim_yorumu = "İşlem hacmi son dönemde sakin. Bu da hareketlerin şimdilik daha temkinli olduğunu düşündürür."
    else:
        hacim_yorumu = "İşlem hacmi son 20 günlük ortalamaya yakın. Şimdilik dengeli bir ilgi var."

    if son_fiyat > ma20 > ma50:
        trend_yorumu = "Fiyat hem kısa hem orta vadeli ortalamaların üzerinde. Bu görünüm alıcıların hâlen güçlü olduğunu anlatır."
    elif son_fiyat > ma20:
        trend_yorumu = "Fiyat kısa vadede güçlü kalıyor ama orta vadeli görünüm tamamen netleşmiş değil."
    else:
        trend_yorumu = "Fiyat hareketli ortalamaların altında kalıyorsa satış baskısı daha belirgin kabul edilir."

    if rsi >= 70:
        momentum_yorumu = f"RSI {rsi:.1f} seviyesinde. Bu, hareketin güçlendiğini ama kısa vadede düzeltme riskinin de arttığını gösterir."
    elif rsi <= 30:
        momentum_yorumu = f"RSI {rsi:.1f} seviyesinde. Bu bölge genelde aşırı satım olarak görülür; tepki yükselişi ihtimali artabilir."
    elif rsi >= 50:
        momentum_yorumu = f"RSI {rsi:.1f} seviyesinde ve nötr-pozitif bölgede. Yani momentum tamamen taşmamış ama alıcılar hafif önde."
    else:
        momentum_yorumu = f"RSI {rsi:.1f} seviyesinde ve nötr-zayıf bölgede. Bu da fiyatın şimdilik kararsız veya baskı altında olabileceğini gösterir."

    seviye_yorumu = (
        f"Mevcut fiyat kısa vadeli desteğe yaklaşık %{destek_uzaklik:.1f}, kısa vadeli dirence ise yaklaşık %{direnc_uzaklik:.1f} uzaklıkta. "
        f"Destek bölgesi {yakin_destek:.2f} TL, direnç bölgesi ise {yakin_direnc:.2f} TL civarında."
    )

    if grafik_modu == "📖 Kolay Anlatım":
        return f"""
#### 🧭 Kolay Grafik Anlatımı

**Bu grafik bana ne söylüyor?**  
{ana_trend}. {trend_yorumu}

**Şu an en önemli seviyeler neresi?**  
{seviye_yorumu}

**Bu görünüm nasıl okunur?**  
Mavi çizgi fiyatın genel yönünü gösterir. Yeşil alan alıcıların devreye girebileceği destek bölgesini, kırmızı alan ise fiyatın zorlanabileceği direnç bölgesini anlatır.

**Ben kullanıcı olarak neye bakmalıyım?**  
Fiyat desteğe yaklaşıp tutunuyorsa güç korunuyor olabilir. Fiyat direnç bölgesine yaklaşınca satış baskısı artabilir. Bu yüzden en önce fiyatın destekten tepki verip vermediğine ve dirence yaklaşınca zorlanıp zorlanmadığına bakabilirsin.
"""

    return f"""
#### 🧭 Detaylı Teknik Açıklama

**Ana trend:** {ana_trend}  
{trend_yorumu}

**Kısa vade momentum:** {momentum_durumu}  
{momentum_yorumu}

**Fiyatın konumu:**  
{seviye_yorumu}

**Hacim ne anlatıyor?**  
{hacim_yorumu}

**Bu grafikte neye bakmalıyım?**  
Bu görünümde mumlar günlük fiyat hareketini, mavi ve turuncu çizgiler MA20 ve MA50 yönünü, RSI paneli momentum gücünü ve hacim sütunları piyasadaki ilginin artıp artmadığını gösterir. Teknik okuma yaparken önce fiyatın MA20/MA50 üstünde mi altında mı olduğuna, sonra RSI'ın 30-70 bandındaki yerine ve son olarak hacmin hareketi destekleyip desteklemediğine bakılır.
"""

st.title("📊 Selin's Yatırım Aracı")

with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2933/2933116.png", width=80)

    # --- Kullanıcı Bilgisi & Çıkış ---
    kullanici = st.session_state.kullanici
    goruntu_ad = kullanici.get("full_name") or kullanici.get("email", "Kullanıcı")
    risk_etiket = {
        "conservative": "🛡️ Muhafazakâr",
        "balanced":     "⚖️ Dengeli",
        "aggressive":   "🚀 Agresif",
    }.get(kullanici.get("risk_profile"), "—")

    st.markdown(f"""<div style='background:rgba(56,189,248,0.08);border:1px solid rgba(56,189,248,0.2);
        border-radius:10px;padding:0.75rem 1rem;margin-bottom:0.5rem'>
        <b>👤 {goruntu_ad}</b><br>
        <span style='font-size:0.8rem;color:#94a3b8'>{kullanici.get('email','')}</span><br>
        <span style='font-size:0.8rem;color:#38bdf8'>{risk_etiket}</span>
    </div>""", unsafe_allow_html=True)

    if st.button("🚪 Çıkış Yap", use_container_width=True, key="logout_btn"):
        st.session_state.logged_in = False
        st.session_state.kullanici = None
        st.session_state.pop("ajan_calistirici", None)
        st.rerun()

    st.markdown("---")
    st.header("⚙️ Kontrol Paneli")
    st.caption("Aşağıdan endeks ve hisse seçerek paneli güncelleyin.")
    
    bist_30, bist_100 = get_bist_lists()
    bist_tum = get_all_bist()

    if "aktif_hisse" not in st.session_state:
        st.session_state.aktif_hisse = bist_30[0]

    if "endeks_secimi" not in st.session_state:
        st.session_state.endeks_secimi = "BİST 30"

    endeks_secenekleri = ["BİST 30", "BİST 100", "TÜM HİSSELER"]
    idx = endeks_secenekleri.index(st.session_state.endeks_secimi) if st.session_state.endeks_secimi in endeks_secenekleri else 0
    endeks_secim = st.radio("Endeks Seçimi:", endeks_secenekleri, horizontal=True, index=idx)

    if endeks_secim != st.session_state.endeks_secimi:
        st.session_state.endeks_secimi = endeks_secim
        st.rerun()

    with st.form("hisse_arama_formu", clear_on_submit=True):
        st.text_input("🔍 Hisse Ara (Hızlı Bul):", placeholder="Örn: THYAO, AKBNK, SASA...", key="hisse_ara_input_form")
        arama_submit = st.form_submit_button("Ara", use_container_width=True)

        if arama_submit:
            girdi = st.session_state.hisse_ara_input_form.upper().strip()
            if girdi:
                b30, b100 = get_bist_lists()
                b_tum = get_all_bist()
                if girdi in b30:
                    st.session_state.endeks_secimi = "BİST 30"
                    st.session_state.aktif_hisse = girdi
                elif girdi in b100:
                    st.session_state.endeks_secimi = "BİST 100"
                    st.session_state.aktif_hisse = girdi
                elif girdi in b_tum:
                    st.session_state.endeks_secimi = "TÜM HİSSELER"
                    st.session_state.aktif_hisse = girdi
                else:
                    # Listede olmasa bile yfinance'te dene (kullanıcı manuel girdiyse)
                    st.session_state.endeks_secimi = "TÜM HİSSELER"
                    st.session_state.aktif_hisse = girdi
                st.rerun()

    if st.session_state.endeks_secimi == "BİST 30":
        gosterilecek_liste = bist_30
    elif st.session_state.endeks_secimi == "BİST 100":
        gosterilecek_liste = bist_100
    else:
        gosterilecek_liste = bist_tum
    
    if st.session_state.aktif_hisse not in gosterilecek_liste:
        st.session_state.aktif_hisse = gosterilecek_liste[0]

    secili_index = gosterilecek_liste.index(st.session_state.aktif_hisse)
    hisse_secim = st.selectbox("Hisse Senedi (Canlı):", gosterilecek_liste, index=secili_index)
    
    if hisse_secim != st.session_state.aktif_hisse:
        st.session_state.aktif_hisse = hisse_secim
        st.rerun()
        
    if "gecmis_hisseler" not in st.session_state:
        st.session_state.gecmis_hisseler = []
    
    if hisse_secim not in st.session_state.gecmis_hisseler:
        if len(st.session_state.gecmis_hisseler) >= 5:
            st.session_state.gecmis_hisseler.pop(0)
        st.session_state.gecmis_hisseler.append(hisse_secim)
        
    st.markdown("---")
    st.markdown("##### 📌 Son Bakılanlar")
    for h in reversed(st.session_state.gecmis_hisseler):
        if h != hisse_secim:
            st.caption(f"👁️ {h}")
            
    st.markdown("---")
    st.markdown("💡 *Selin Yatırım Otonom AI*")

hisse_kodu = f"{hisse_secim}.IS"

tab_ana, tab_kor_test = st.tabs(["📊 Canlı Analiz", "🔬 Kör Test (Simülatör)"])

with tab_kor_test:
    import kor_test_ui
    kor_test_ui.render_kor_test(hisse_secim, ajan_calistirici)

with tab_ana:
    col_sol, col_sag = st.columns([55, 45])

    with col_sol:
        st.subheader(f"📈 {hisse_secim} Piyasa Verileri")
        try:

            teknik_data = teknik_hesapla(hisse_secim)

            if teknik_data:
                st.metric(
                    label="Anlık Fiyat", 
                    value=f"{teknik_data['son_fiyat']:.2f} ₺",
                    delta=f"{teknik_data['gunluk_degisim']:.2f} ₺ (%{teknik_data['gunluk_yuzde']:.2f})"
                )
                st.caption(f"🕒 **Sistem Senkronizasyonu:** {teknik_data['son_guncelleme']}  \n*(Veriler Yahoo Finance üzerinden ~15 dk gecikmelidir.)*")

                #Quant skor sistemi
                toplam_skor = teknik_data['toplam_skor']
                skor_metni = f"Puan: {toplam_skor} / +3"

                #Sinyal belirle ve Aşırı Alım Filtresinden geçir
                rsi_val = teknik_data['rsi']
                if toplam_skor == 3:
                    sinyal = "Aşırı Alım - Güçlü Trend 🟨" if rsi_val > 70 else "Güçlü Al 🚀"
                elif toplam_skor >= 1:
                    sinyal = "Aşırı Alım (Düzeltme Riski) 🟨" if rsi_val > 70 else "Al 🟢"
                elif toplam_skor == 0:
                    sinyal = "Bekle 🟡"
                elif toplam_skor > -3:
                    sinyal = "Aşırı Satım Tab tabanı 🟩" if rsi_val < 30 else "Sat 🔴"
                else:
                    sinyal = "Güçlü Sat 📉"

                trend_yonu = "Yükseliş (Bullish) 🟢" if teknik_data['t_skor'] == 1 else "Düşüş (Bearish) 🔴"
                risk_seviyesi = "Yüksek 🟥" if teknik_data['volatilite'] > 50 else ("Orta 🟨" if teknik_data['volatilite'] > 25 else "Düşük 🟩")

                st.markdown(f"##### ⚡ Hızlı Özet Paneli ({skor_metni})")
                k1, k2, k3, k4 = st.columns(4)
                k1.info(f"**📈 Trend:**\n\n{trend_yonu}")
                k2.success(f"**🧠 Quant Sinyal:**\n\n{sinyal}\n\n({skor_metni})")
                k3.warning(f"**⚠️ Risk Seviyesi:**\n\n{risk_seviyesi}")
                k4.error(f"**🎯 Kısa Vade Des/Dir:**\n\n{teknik_data['yakin_destek']:.2f} | {teknik_data['yakin_direnc']:.2f}")
                st.markdown("---")

                #Grafik modu seçici
                grafik_modu = st.radio(
                    "Grafik Görünümü",
                    ["📖 Kolay Anlatım", "📈 Detaylı Teknik"],
                    horizontal=True,
                    key="grafik_modu",
                    label_visibility="collapsed"
                )

                # Dinamik Grafik Yapısı
                if grafik_modu == "📖 Kolay Anlatım":
                    fig = make_subplots(rows=1, cols=1)
                    chart_height = 450
                else:
                    fig = make_subplots(
                        rows=3, cols=1, 
                        shared_xaxes=True, 
                        vertical_spacing=0.05, 
                        row_heights=[0.6, 0.2, 0.2]
                    )
                    chart_height = 650

                df_chart = teknik_data['df']
                son_fiyat_g = teknik_data['son_fiyat']
                yakin_d = teknik_data['yakin_destek']
                yakin_dir = teknik_data['yakin_direnc']
                ana_d = teknik_data['ana_destek']

                if grafik_modu == "📖 Kolay Anlatım":
                    # Kolay Anlatım: Alan Grafiği
                    fig.add_trace(go.Scatter(
                        x=df_chart.index, y=df_chart['Close'],
                        fill='tozeroy', name='Fiyat',
                        line=dict(color='#38bdf8', width=3),
                        fillcolor='rgba(56, 189, 248, 0.1)'
                    ), row=1, col=1)
                else:
                    # Detaylı Teknik: Candlestick + MA
                    fig.add_trace(go.Candlestick(
                        x=df_chart.index,
                        open=df_chart['Open'], high=df_chart['High'],
                        low=df_chart['Low'], close=df_chart['Close'],
                        name='Fiyat',
                        increasing_line_color='#22c55e', decreasing_line_color='#ef4444'
                    ), row=1, col=1)

                    # Ortalamalar
                    fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['MA20'], name='MA20', line=dict(color='#3b82f6', width=1.5)), row=1, col=1)
                    fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['MA50'], name='MA50', line=dict(color='#f59e0b', width=1.5)), row=1, col=1)

                # K.V. Direnç (Kırmızı)
                fig.add_hline(y=yakin_dir, line_dash="dash", line_color="#ef4444", annotation_text=f"K.V. Direnç: {yakin_dir:.2f}", 
                             annotation_position="top right", row=1, col=1)
                # K.V. Destek (Yeşil)
                fig.add_hline(y=yakin_d, line_dash="dash", line_color="#22c55e", annotation_text=f"K.V. Destek: {yakin_d:.2f}", 
                             annotation_position="bottom right", row=1, col=1)
                # Ana Destek (Mor)
                fig.add_hline(y=ana_d, line_dash="dot", line_color="#a855f7", annotation_text=f"Ana Destek: {ana_d:.2f}", 
                             annotation_position="bottom left", row=1, col=1)

                if grafik_modu == "📈 Detaylı Teknik":
                    # RSI Paneli (Row 2)
                    fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['RSI'], name='RSI', line=dict(color='#818cf8', width=1.5)), row=2, col=1)
                    fig.add_hline(y=70, line_dash="dash", line_color="rgba(239, 68, 68, 0.3)", row=2, col=1)
                    fig.add_hline(y=30, line_dash="dash", line_color="rgba(34, 197, 94, 0.3)", row=2, col=1)

                    # Hacim Paneli (Row 3)
                    h_colors = ['#22c55e' if row['Close'] >= row['Open'] else '#ef4444' for _, row in df_chart.iterrows()]
                    fig.add_trace(go.Bar(x=df_chart.index, y=df_chart['Volume'], name='Hacim', marker_color=h_colors), row=3, col=1)

                fig.update_layout(
                    template='plotly_dark',
                    height=chart_height,
                    margin=dict(l=0, r=0, t=20, b=0),
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    xaxis_rangeslider_visible=False,
                    showlegend=False,
                    hovermode='x unified'
                )

                # Eksen Ayarları
                fig.update_yaxes(title_text="Fiyat", row=1, col=1)
                if grafik_modu == "📈 Detaylı Teknik":
                    fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
                    fig.update_yaxes(title_text="Hacim", row=3, col=1)

                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

                with st.expander("🧭 Grafiği Açıkla", expanded=False):
                    st.markdown(grafik_aciklamasi_uret(teknik_data, grafik_modu))

            else:
                st.warning("Bu hisse için yeterli tarihsel grafik verisi bulunamadı.")
        except Exception as e:
            st.warning("Grafik yüklenemedi...")


    with col_sag:
        st.subheader("💬 AI Analisti")

        tab_analiz, tab_teknik, tab_haber = st.tabs(["📊 Analiz", "⚡ Teknik", "📰 Haber"])

        with tab_analiz:
            st.markdown("##### 🚀 Hızlı Komutlar")
            col_btn1, col_btn2, col_btn3, col_btn4 = st.columns(4)

            with col_btn1:
                if st.button("📈 Kısa Vadeli", width="stretch", key="btn_short"):
                    sorgu = f"{st.session_state.aktif_hisse} için 3-10 işlem günü içinde kısa vadeli trade planı analiz et"
                    st.session_state.mesajlar.append({"role": "user", "content": sorgu})
                    st.rerun()

            with col_btn2:
                if st.button("📅 Uzun Vadeli", width="stretch", key="btn_long"):
                    sorgu = f"{st.session_state.aktif_hisse} için 1-3 aylık orta vadeli yatırım planı analiz et"
                    st.session_state.mesajlar.append({"role": "user", "content": sorgu})
                    st.rerun()

            with col_btn3:
                if st.button("⚠️ Risk Analizi", width="stretch", key="btn_risk"):
                    sorgu = f"{st.session_state.aktif_hisse} için destek/direnç tablosu ve risk analizi yap"
                    st.session_state.mesajlar.append({"role": "user", "content": sorgu})
                    st.rerun()

            with col_btn4:
                if st.button("❓ What If?", width="stretch", key="btn_whatif"):
                    if "scenario_mode" not in st.session_state:
                        st.session_state.scenario_mode = not st.session_state.get("scenario_mode", False)
                    else:
                        st.session_state.scenario_mode = not st.session_state.scenario_mode
                    st.rerun()

            # SCENARIO MODE FORMU
            if st.session_state.get("scenario_mode", False):
                st.markdown("---")
                with st.expander("🎯 Senaryo Simülatörü - What If? Analizi", expanded=True):
                    st.markdown("##### 📊 Scenario Seçin")

                    scenario_type = st.selectbox(
                        "Hangi senaryoyu analiz etmek istersin?",
                        ["Fiyat Değişimi (%)", "RSI Değeri", "Volatilite Artışı", "Hacim Artışı", "Trent Değişimi"]
                    )

                    if scenario_type == "Fiyat Değişimi (%)":
                        col_s1, col_s2, col_s3 = st.columns(3)
                        with col_s1:
                            fiyat_dusus = st.slider("🔴 Fiyat %", -10, 0, -5, step=1, key="price_down")
                        with col_s2:
                            st.write("")
                        with col_s3:
                            fiyat_artis = st.slider("🟢 Fiyat %", 0, 10, 5, step=1, key="price_up")

                        scenario_sorgu = f"{st.session_state.aktif_hisse} için şu senaryoları analiz et:\n- Fiyat %{fiyat_dusus} düşerse (bearish senaryo)\n- Fiyat %{fiyat_artis} artarsa (bullish senaryo)\nHer senaryoda destek/direnç ve risk-fırsat nasıl değişir?"

                    elif scenario_type == "RSI Değeri":
                        rsi_min = st.slider("RSI En Düşük", 20, 50, 30, key="rsi_min")
                        rsi_max = st.slider("RSI En Yüksek", 50, 80, 70, key="rsi_max")
                        scenario_sorgu = f"{st.session_state.aktif_hisse} için şu senaryoları analiz et:\n- RSI {rsi_min}'e düşerse (aşırı satım)\n- RSI {rsi_max}'e çıkarsa (aşırı alım)\nBu durumda senaryo planı nedir?"

                    elif scenario_type == "Volatilite Artışı":
                        vol_yuksek = st.slider("Volatilite Artışı (%)", 0, 100, 30, key="vol_inc")
                        scenario_sorgu = f"{st.session_state.aktif_hisse} için volatilite %{vol_yuksek} artarsa (dalgalanma artarsa) ne yapılmalı? Giriş, stop-loss, pozisyon boyutu nasıl değişir?"

                    elif scenario_type == "Hacim Artışı":
                        hacim_faktor = st.slider("Hacim Katı", 1.0, 5.0, 2.0, step=0.5, key="vol_mult")
                        scenario_sorgu = f"{st.session_state.aktif_hisse} için hacim {hacim_faktor}x artarsa, momentum ve kırılım ihtimali nasıl değişir?"

                    else: 
                        trend_secenek = st.selectbox("Trend Değişimi", ["Bullish → Bearish", "Bearish → Neutral", "Sideways → Breakout"], key="trend_change")
                        scenario_sorgu = f"{st.session_state.aktif_hisse} trenди {trend_secenek} dönüşürse, yeni alım-satım planı nedir? Destek/direnç seviyeleri nasıl yeniden tanımlanmalı?"

                    st.markdown("---")
                    if st.button("🚀 Scenario Analisi Yap", width="stretch", key="btn_scenario_run"):
                        st.session_state.mesajlar.append({"role": "user", "content": scenario_sorgu})
                        st.session_state.scenario_mode = False
                        st.rerun()

            st.markdown("---")
            if "last_hisse" not in st.session_state:
                st.session_state.last_hisse = None

            # Hisse değiştiğinde ekranı temizle ama hafızayı arka planda tutacağız
            if st.session_state.aktif_hisse != st.session_state.last_hisse:
                st.session_state.mesajlar = [{"role": "assistant", "content": f"👋 Merhaba! {st.session_state.aktif_hisse} için tertemiz bir sayfa açtım. Ama merak etme, geçmişte konuştuklarımızı hatırlıyorum!"}]
                st.session_state.last_hisse = st.session_state.aktif_hisse

            sohbet_kutusu = st.container(height=450)

            with sohbet_kutusu:
                if "mesajlar" not in st.session_state:
                    st.session_state.mesajlar = [{"role": "assistant", "content": "👋 Merhaba! Seçtiğiniz hisseyle ilgili analiz için üstteki butonları kullanın veya doğrudan soru sorabilirsiniz."}]

                for mesaj in st.session_state.mesajlar:
                    with st.chat_message(mesaj["role"]):
                        st.markdown(mesaj["content"])

            if soru := st.chat_input("Soru sor veya komut yaz..."):
                st.session_state.mesajlar.append({"role": "user", "content": soru})

                # Soru metnini SADECE özel karakterleri temizle, sonra alias ara
                soru_temiz = soru.upper().replace("'", "").replace('"', "").replace("-", "")

                alias_dict = {
                    "ASELSAN": "ASELS", "ASELS": "ASELS",
                    "AKBANK": "AKBNK", "AKBNK": "AKBNK",
                    "TÜPRAŞ": "TUPRS", "TUPRAS": "TUPRS", "TUPRS": "TUPRS",
                    "GARANTİ": "GARAN", "GARANTI": "GARAN", "GARAN": "GARAN",
                    "ŞİŞE": "SISE", "SISE": "SISE",
                    "THY": "THYAO", "HAVA": "THYAO", "THYAO": "THYAO",
                    "EREĞLİ": "EREGL", "EREGLI": "EREGL", "EREGL": "EREGL",
                    "PEGASUS": "PGSUS", "PGSUS": "PGSUS",
                    "BİM": "BIMAS", "BIMAS": "BIMAS",
                    "KOÇ": "KCHOL", "KCHOL": "KCHOL",
                    "SABANCI": "SAHOL", "SAHOL": "SAHOL",
                    "YAPI": "YKBNK", "YAPIKREDI": "YKBNK", "YKBNK": "YKBNK",
                    "PETKİM": "PETKM", "PETKIM": "PETKM", "PETKM": "PETKM",
                    "TCELL": "TCELL", "TURKCELL": "TCELL",
                    "TELEKOM": "TTKOM", "TTKOM": "TTKOM",
                    "SASA": "SASA",
                    "HEKTAŞ": "HEKTS", "HEKTAS": "HEKTS", "HEKTS": "HEKTS",
                    "FORD": "FROTO", "FROTO": "FROTO",
                    "TOFAŞ": "TOASO", "TOFAS": "TOASO", "TOASO": "TOASO",
                    "HISSEDARI": "HASBG"
                }

                yeni_h_kod = None
                for k, v in alias_dict.items():
                    if k in soru_temiz:
                        yeni_h_kod = v
                        break

                if not yeni_h_kod:
                    bist30_tmp, bist100_tmp = get_bist_lists()
                    bist_tum_tmp = get_all_bist()
                    for h in bist_tum_tmp:
                        if h in soru_temiz.split():
                            yeni_h_kod = h
                            break

                if yeni_h_kod and yeni_h_kod != st.session_state.aktif_hisse:
                    st.session_state.aktif_hisse = yeni_h_kod
                    bist30_tmp, bist100_tmp = get_bist_lists()
                    bist_tum_tmp = get_all_bist()
                    if yeni_h_kod in bist30_tmp:
                        st.session_state.endeks_secimi = "BİST 30"
                    elif yeni_h_kod in bist100_tmp:
                        st.session_state.endeks_secimi = "BİST 100"
                    else:
                        st.session_state.endeks_secimi = "TÜM HİSSELER"

                # Kullanıcı mesajını hafızaya kaydet
                bellek.mesaj_kaydet(st.session_state.aktif_hisse, "USER", soru)

                st.rerun()

            # Yanıt bloğu
            if len(st.session_state.mesajlar) > 0 and st.session_state.mesajlar[-1]["role"] == "user":
                soru = st.session_state.mesajlar[-1]["content"]
                with st.spinner("AI geçmişi hatırlıyor ve analiz ediyor... 🧠"):
                    try:
                        if teknik_analiz_sorusu_mu(soru):
                            # Eski analizlerdeki sayılar/RR yeni cevabı kirletmesin.
                            tam_hafiza = [{
                                "role": "user",
                                "content": (
                                    f"{soru}\n\n"
                                    "ÖNEMLİ: Bu bir güncel sayısal teknik analiz isteğidir. "
                                    "Geçmiş sohbetlerdeki Entry, Stop, TP, R/R, destek ve direnç değerlerini kullanma. "
                                    "Güncel sayılar için mutlaka fiyat_ve_yon_analizcisi aracını çağır ve R/R değerlerini araçtan aynen kopyala."
                                )
                            }]
                        else:
                            # 1. Veritabanından geçmişi çek (AI'ya vermek için)
                            db_gecmis = bellek.sohbet_gecmisi_getir(st.session_state.aktif_hisse, limit=10)

                            # 2. Mevcut oturumdaki mesajlar
                            oturum_gecmisi = st.session_state.mesajlar[-3:]

                            # 3. Hepsini birleştir (Sadece AI görsün)
                            tam_hafiza = db_gecmis + oturum_gecmisi

                        yanit = ajan_calistirici.invoke({"messages": tam_hafiza})
                        icerik = yanit["messages"][-1].content

                        if isinstance(icerik, list):
                            cevap_metni = " ".join([m.get("text", "") for m in icerik if isinstance(m, dict) and "text" in m])
                        else:
                            cevap_metni = str(icerik)

                        # Ham log (Terminal için)
                        print(f"DEBUG - Ham Cevap: {cevap_metni[:100]}...")

                        # Fiziksel HTML süzgeci
                        temiz_cevap = re.sub(r'<[^<]+?>', '', cevap_metni).strip()

                        if not temiz_cevap:
                            temiz_cevap = "⚠️ Asistan cevap üretti ancak içerik boş veya hatalı formatta (HTML temizleme sonrası veri kalmadı)."

                        # Asistan cevabını hafızaya kaydet
                        bellek.mesaj_kaydet(st.session_state.aktif_hisse, "AGENT", temiz_cevap)

                        st.session_state.mesajlar.append({"role": "assistant", "content": temiz_cevap})
                        st.rerun()
                    except Exception as e:
                        error_msg = str(e)
                        print(f"🚨 ANALIZ HATASI: {error_msg}")
                        # Kullanıcıya dürüstçe hatayı göster (Boş balon yerine)
                        if "429" in error_msg or "quota" in error_msg.lower():
                            display_err = "🔴 **HATA: OpenAI Kota Sınırı Aşıldı.** Lütfen OpenAI hesabınızdaki limitleri ve kredinizi kontrol edin."
                        elif "401" in error_msg:
                            display_err = "🔴 **HATA: OpenAI API Anahtarı Geçersiz.** Lütfen .env dosyasındaki OPENAI_API_KEY değerini kontrol edin."
                        else:
                            display_err = f"⚠️ **HATA OLUŞTU:** {error_msg}"

                        st.session_state.mesajlar.append({"role": "assistant", "content": display_err})
                        st.rerun()

        with tab_teknik:
            st.markdown("### ⚡ Teknik Analiz Detayları - Karar Makinesi")

            try:
                # Merkezi teknik hesaplama fonksiyonunu kullan

                teknik_data = teknik_hesapla(st.session_state.aktif_hisse)

                if teknik_data:
                    # Değişkenleri çıkar
                    ma20 = teknik_data['ma20']
                    ma50 = teknik_data['ma50']
                    ma200 = teknik_data['ma200']
                    rsi = teknik_data['rsi']
                    macd = teknik_data['macd']
                    signal = teknik_data['signal']
                    volatilite = teknik_data['volatilite']
                    destek = teknik_data['yakin_destek']
                    direnc = teknik_data['yakin_direnc']
                    toplam_skor = teknik_data['toplam_skor']
                    df = teknik_data['df']
                    son_fiyat = teknik_data['son_fiyat']

                    st.markdown("#### 📊 Teknik Skor")
                    col_skor1, col_skor2, col_skor3 = st.columns(3)
                    with col_skor1:
                        if toplam_skor >= 2:
                            st.success(f"**{toplam_skor:+d} / +3**\n🟢 Güçlü Teknik Yapı")
                        elif toplam_skor >= 0:
                            st.warning(f"**{toplam_skor:+d} / +3**\n🟡 Orta Technikal Durumu")
                        else:
                            st.error(f"**{toplam_skor:+d} / +3**\n🔴 Zayıf Teknik")

                    st.markdown("#### 📊 Momentum Paneli")

                    if ma20 > ma50 > ma200:
                        ma_status = "🟢 Güçlü Uptrend (20>50>200)"
                    elif ma20 > ma50:
                        ma_status = "🟡 Orta Uptrend (20>50)"
                    else:
                        ma_status = "🔴 Downtrend (20<50)"

                    if rsi < 30:
                        rsi_status = f"🟢 Aşırı Satım ({rsi:.1f})"
                    elif 30 <= rsi <= 45:
                        rsi_status = f"🟢 Optimal ({rsi:.1f})"
                    elif 45 < rsi < 70:
                        rsi_status = f"🟡 Güçlü ({rsi:.1f})"
                    else:
                        rsi_status = f"🔴 Aşırı Alım ({rsi:.1f})"

                    macd_status = "🟢 Bullish" if macd > signal else "🔴 Bearish"

                    if volatilite > 50:
                        vol_status = f"🔴 Çok Yüksek ({volatilite:.1f}%)"
                    elif volatilite > 25:
                        vol_status = f"🟡 Orta ({volatilite:.1f}%)"
                    else:
                        vol_status = f"🟢 Düşük ({volatilite:.1f}%)"

                    momentum_text = f"""
    **MA (Hareketli Ort.):** {ma_status}  
    **RSI (Momentum):** {rsi_status}  
    **MACD (Trend):** {macd_status}  
    **Volatilite:** {vol_status}
    """
                    st.info(momentum_text)

                    st.markdown("#### ⚡ RSI Bölgesi Analizi")

                    rsi_normalized = rsi / 100

                    if rsi < 30:
                        zone = "🟢 AŞIRI SATIM (Alım Fırsatı)"
                        zone_color = "green"
                    elif 30 <= rsi <= 45:
                        zone = "🟢 OPTİMAL BÖLGE"
                        zone_color = "green"
                    elif 45 < rsi < 70:
                        zone = "🟡 GÜÇLÜ (Dikkatli)"
                        zone_color = "orange"
                    else:
                        zone = "🔴 AŞIRI ALIM (Satış Riski)"
                        zone_color = "red"

                    st.markdown(f"**{zone}**")

                    col_rsi_gauge = st.columns(1)[0]

                    col_r1, col_r2, col_r3, col_r4 = st.columns(4)
                    with col_r1:
                        st.caption("🟢 Satım\n(0-30)")
                    with col_r2:
                        st.caption("🟢 Optimal\n(30-45)")
                    with col_r3:
                        st.caption("🟡 Güçlü\n(45-70)")
                    with col_r4:
                        st.caption("🔴 Alım\n(70-100)")

                    st.progress(rsi_normalized, text=f"{rsi:.1f}")

                    st.caption(f"📍 {rsi:.1f} RSI → {'Satın al' if rsi < 30 else ('Optimal' if rsi <= 45 else ('Cevap ver' if rsi < 70 else 'Sat'))}")

                    st.markdown("#### 🎯 Seviyeler")
                    col_s1, col_s2, col_s3 = st.columns(3)
                    with col_s1:
                        st.metric("Fiyat", f"{son_fiyat:.2f} TL")
                    with col_s2:
                        fark_d = ((direnc/son_fiyat - 1)*100)
                        st.metric("Direnç", f"{direnc:.2f} TL", f"+{fark_d:.1f}%")
                    with col_s3:
                        fark_s = ((1 - destek/son_fiyat)*100)
                        st.metric("Destek", f"{destek:.2f} TL", f"-{fark_s:.1f}%")

                    st.markdown("#### 🎯 Aktif Setup & Sinyal")

                    if son_fiyat >= direnc:
                        setup = "Breakout Başladı"
                        setup_color = "success"
                    elif son_fiyat >= destek * 1.02 and son_fiyat < direnc:
                        setup = "Consolidation - Bekle"
                        setup_color = "info"
                    else:
                        setup = "Zayıf Setup"
                        setup_color = "warning"

                    # Sinyal belirle
                    if toplam_skor >= 2 and son_fiyat > destek * 1.01:
                        signal = "Al Sinyali"
                        signal_color = "success"
                    elif toplam_skor >= 0 and 30 <= rsi <= 70:
                        signal = "Teyit Bekleniyor"
                        signal_color = "info"
                    else:
                        signal = "Bekleme"
                        signal_color = "warning"

                    col_sig1, col_sig2 = st.columns(2)
                    with col_sig1:
                        if setup_color == "success":
                            st.success(f"🏷️ Setup: {setup}")
                        elif setup_color == "warning":
                            st.warning(f"🏷️ Setup: {setup}")
                        else:
                            st.info(f"🏷️ Setup: {setup}")

                    with col_sig2:
                        if signal_color == "success":
                            st.success(f"📡 Sinyal: {signal}")
                        elif signal_color == "warning":
                            st.warning(f"📡 Sinyal: {signal}")
                        else:
                            st.info(f"📡 Sinyal: {signal}")

                    st.markdown("---") # Bölücü eklendi
                    st.markdown("#### Teknik Analiz Grafiği")

                    # Plotly Detaylı Grafik (Teknik Tab)
                    fig_detay = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                                             vertical_spacing=0.03, row_heights=[0.75, 0.25])

                    fig_detay.add_trace(go.Candlestick(
                        x=df.index,
                        open=df['Open'], high=df['High'],
                        low=df['Low'], close=df['Close'],
                        name='Fiyat'
                    ), row=1, col=1)

                    # Ortalamalar
                    fig_detay.add_trace(go.Scatter(x=df.index, y=df['MA20'], name='MA20', line=dict(color='#3b82f6', width=1.5)), row=1, col=1)
                    fig_detay.add_trace(go.Scatter(x=df.index, y=df['MA50'], name='MA50', line=dict(color='#f59e0b', width=1.5)), row=1, col=1)
                    fig_detay.add_trace(go.Scatter(x=df.index, y=df['MA200'], name='MA200', line=dict(color='#ef4444', width=2)), row=1, col=1)

                    # Hacim
                    colors = ['#22c55e' if row['Close'] >= row['Open'] else '#ef4444' for _, row in df.iterrows()]
                    fig_detay.add_trace(go.Bar(x=df.index, y=df['Volume'], name='Hacim', marker_color=colors), row=2, col=1)

                    fig_detay.update_layout(
                        template='plotly_dark',
                        height=600,
                        margin=dict(l=0, r=0, t=30, b=0),
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        xaxis_rangeslider_visible=False,
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                    )
                    st.plotly_chart(fig_detay, use_container_width=True)

                    st.caption("💡 İpucu: Grafiği sağa sola sürükleyebilir, farenin tekerleğiyle zoom yapabilirsiniz.")

            except Exception as e:
                st.warning(f"Teknik veri yüklenemedi: {str(e)}")

        with tab_haber:
            st.markdown("### 📰 Sentiment Analizli Haber Merkezi")
            st.caption("AI, piyasa haberlerini toplar ve teknik trendinize göre etki analizi yapar.")

            try:
                # 1. Buton ile isteğe bağlı haber çekimi (Token harcamasını engellemek için)
                if st.button("🚀 Haberi Analiz Et", width="stretch", type="primary"):
                    with st.spinner("AI Haberleri Okuyor ve Yorumluyor... ⏳ (Bu işlem 5-10 saniye sürebilir)"):

                        # Haberleri analiz et (Cache Fix: clear() kaldırıldı)
                        # ui_haberleri_analiz_et.clear()

                        # Trend bilgisi
                        t_data = teknik_hesapla(st.session_state.aktif_hisse)
                        trend_durumu = t_data['trend_durumu'] if t_data else "Bilinmiyor"

                        haber_listesi = ui_haberleri_analiz_et(st.session_state.aktif_hisse, trend_durumu)

                        if haber_listesi == "QUOTA_EXCEEDED":
                            st.error("⚠️ **OpenAI Kota Sınırı Aşıldı!** Lütfen OpenAI hesabınızdaki kredi durumunu kontrol edin.")
                        elif haber_listesi == "INVALID_KEY":
                            st.error("🔑 **OpenAI API Anahtarı Geçersiz!** `.env` dosyasındaki `OPENAI_API_KEY` değerini kontrol edin.")
                        elif isinstance(haber_listesi, str) and haber_listesi.startswith("ERROR:"):
                            st.error(f"❌ **Haber modülü hatası:** {haber_listesi[6:]}")
                        elif haber_listesi == "NO_DATA":
                            st.warning("📡 **Kaynaklardan veri alınamadı.**")
                            st.info(
                                "Olası nedenler:\n"
                                "- DuckDuckGo arama servisi geçici olarak yanıt vermiyor\n"
                                "- İnternet bağlantısı kesintisi\n\n"
                                "💡 Bu hisse için teknik analiz sekmesindeki verilere güvenebilirsiniz."
                            )
                        elif haber_listesi == "WEAK_CONTENT":
                            st.warning("📰 **Son 7 günde güçlü haber bulunamadı.**")
                            st.info(
                                "Bulunan içerikler analizde değerlendirilmeye yetersiz kaldı.\n\n"
                                "**Ne yapabilirsiniz:**\n"
                                "- Birkaç dakika sonra tekrar deneyin\n"
                                "- KAP.org.tr üzerinden şirket açıklamalarını kontrol edin\n"
                                "- Bu hisse için sinyal daha çok **teknik veriye** dayanıyor"
                            )
                        elif not haber_listesi:
                            st.warning(f"{st.session_state.aktif_hisse} için yeterince anlamlı haber veya duyuru bulunamadı.")
                        else:
                            # Haberleri kalitesine göre ayır (Yeni 3 Etiketli Yapı)
                            ana_haberler = [h for h in haber_listesi if h.get('haber_tipi') in ['Dogrudan Haber', 'Analiz/Derleme']]
                            diger_icerikler = [h for h in haber_listesi if h.get('haber_tipi') == 'Fiyat/Forum Sayfasi']

                            st.markdown("---")

                            # 1. Ana Haberler (KAP, Aracı Kurum, Basın...)
                            if ana_haberler:
                                for h in ana_haberler:
                                    with st.container(border=True):
                                        st.markdown(f"#### 📰 {h.get('baslik', 'Haber Başlığı')}")
                                        st.caption(f"*{h.get('kaynak_zaman', 'Kaynak Bilinmiyor')}* | 🏷️ **{h.get('haber_tipi', 'Haber')}**")
                                        st.markdown(f"**🤖 AI Özeti:** {h.get('ozet', '')}")

                                        c1, c2 = st.columns(2)
                                        duygu = str(h.get('duygu', 'Nötr')).upper()
                                        duygu_st = "🟢 **Pozitif Etki**" if 'POZ' in duygu else ("🔴 **Negatif Etki**" if 'NEG' in duygu else "🟡 **Nötr**")
                                        c1.markdown(f"**⚡ Piyasa:** {duygu_st}")

                                        uyum = str(h.get('teknik_uyum', 'NÖTR')).upper()
                                        uyum_st = "✅ **Teknik ile UYUMLU**" if 'UYUM' in uyum else ("⚠️ **Teknik ile ÇELİŞİYOR**" if 'ÇELİŞ' in uyum or 'CELIS' in uyum else "➖ Nötr")
                                        c2.markdown(f"**📌 Trend:** {uyum_st}")

                                        # Kaynak Linki Butonu
                                        if h.get('link'):
                                            st.link_button("🔗 Kaynağa Git", h.get('link'), width="stretch")
                            else:
                                st.info("Bu periyotta kritik olay haberi bulunamadı.")

                            # 2. Diğer İçerikler (Forumlar, Fiyat Sayfaları)
                            if diger_icerikler:
                                with st.expander("🗨️ Forumlar ve Diğer İçerikler"):
                                    for h in diger_icerikler:
                                        st.markdown(f"**{h.get('baslik')}**")
                                        st.caption(f"{h.get('kaynak_zaman')} | {h.get('ozet')}")
                                        if h.get('link'):
                                            st.caption(f"[Kaynağa Git]({h.get('link')})")
                                        st.divider()

            except Exception as e:
                st.error(f"Haber Modülü Hatası: {str(e)}")
