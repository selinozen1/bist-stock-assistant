import streamlit as st
import datetime
from ajan_merkezi import teknik_hesapla_tarihli, kor_test_skorla
import re

def render_kor_test(hisse_secim, ajan_calistirici):
    st.markdown("### 🔬 Tarihsel Kör Test (Blind Testing) Simülatörü")
    st.markdown("""
    Bu araç, geçmiş bir tarih seçerek yapay zekanın **o tarihte** (geleceği bilmeden) nasıl bir analiz ürettiğini ve 
    sonraki günlerde bu analizin **hedeflerine ulaşıp ulaşmadığını** test etmeni sağlar.
    """)
    
    col_tarih, col_vade, col_btn = st.columns([2, 2, 1])
    
    with col_tarih:
        bugun = datetime.date.today()
        bir_yil_once = bugun - datetime.timedelta(days=365)
        hedef_tarih = st.date_input("Analiz Tarihi Seçin", 
                                   value=bugun - datetime.timedelta(days=60), 
                                   min_value=bir_yil_once, 
                                   max_value=bugun - datetime.timedelta(days=10),
                                   help="Simülasyonun çalışması için seçtiğiniz tarihten sonra piyasanın açık olduğu günler geçmiş olmalıdır.")
    with col_vade:
        vade_gun = st.number_input("Test Vadesi (İş Günü)", min_value=5, max_value=60, value=15, step=1,
                                  help="Analizden sonra kaç iş günü boyunca hedefin/stopun izleneceğini belirler.")
    
    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        baslat_btn = st.button("🚀 Simülasyonu Başlat", type="primary", use_container_width=True)
        
    if baslat_btn:
        tarih_str = hedef_tarih.strftime("%Y-%m-%d")
        
        with st.spinner(f"{tarih_str} tarihi için zaman makinesi çalıştırılıyor..."):
            teknik_data = teknik_hesapla_tarihli(hisse_secim, tarih_str)
            
            if not teknik_data:
                st.error("Seçilen tarih için yeterli geçmiş veri bulunamadı. Lütfen daha yakın bir tarih seçin.")
                st.stop()
                
            # Ajana bağlam olarak sadece o günün verilerini yollayalım
            prompt = f"Lütfen {hisse_secim} hissesi için teknik analiz ver! Güncel veri:\n" + str({
                k: v for k, v in teknik_data.items() if k != "df"
            })
            
            hafiza = [{"role": "user", "content": prompt}]
            
            try:
                yanit = ajan_calistirici.invoke({"messages": hafiza})
                ajan_cevabi = yanit["messages"][-1].content
            except Exception as e:
                st.error(f"Ajan çalıştırılamadı: {e}")
                st.stop()
                
            pb_entry = teknik_data.get("pb_entry", 0)
            pb_stop = teknik_data.get("pb_stop", 0)
            pb_tp1 = teknik_data.get("pb_tp1", 0)
            pb_tp2 = teknik_data.get("pb_tp2", 0)
            
            bo_entry = teknik_data.get("bo_entry", 0)
            bo_stop = teknik_data.get("bo_stop", 0)
            bo_tp1 = teknik_data.get("bo_tp1", 0)
            bo_tp2 = teknik_data.get("bo_tp2", 0)
            bo_trigger = teknik_data.get("bo_trigger", 0)

            pb_oncelik = "Ana / izlenebilir setup" if teknik_data.get("pb_setup_aktif") else "Alternatif / öncelikli değil"
            if teknik_data.get("pb_marj_zayif"):
                pb_oncelik += " (marj zayıf)"

            bo_oncelik = "Ana / izlenebilir setup" if teknik_data.get("bo_setup_gecerli") else "Alternatif / öncelikli değil"
            if teknik_data.get("bo_marj_zayif"):
                bo_oncelik += " (marj zayıf)"
            
            skor_pb = None
            skor_bo = None
            
            if pb_entry > 0 and pb_tp1 > pb_entry:
                skor_pb = kor_test_skorla(hisse_secim, tarih_str, pb_entry, pb_stop, pb_tp1, pb_tp2, vade_gun, is_breakout=False)
            
            if bo_entry > 0 and bo_tp1 > bo_entry:
                skor_bo = kor_test_skorla(
                    hisse_secim,
                    tarih_str,
                    bo_entry,
                    bo_stop,
                    bo_tp1,
                    bo_tp2,
                    vade_gun,
                    is_breakout=True,
                    trigger_price=bo_trigger,
                )
                
            st.markdown("---")
            st.subheader(f"🤖 {tarih_str} Tarihli Ajan Analizi")
            
            col_analiz, col_skor = st.columns([6, 4])
            
            with col_analiz:
                with st.expander("📝 Orijinal Ajan Raporunu Göster", expanded=True):
                    st.markdown(ajan_cevabi)
                    
            with col_skor:
                st.markdown("### 📊 Simülasyon Sonuçları")
                st.info(
                    f"Tetik arama penceresi: {tarih_str} tarihinden sonraki {vade_gun} iş günü. "
                    f"İşlem tetiklenirse hedef/stop sonucu tetik tarihinden sonra ayrıca {vade_gun} iş günü izlenir."
                )
                
                if skor_pb:
                    bg_color = "rgba(74, 222, 128, 0.1)" if "Başarılı" in skor_pb['durum'] else ("rgba(248, 113, 113, 0.1)" if "Başarısız" in skor_pb['durum'] else "rgba(250, 204, 21, 0.1)")
                    st.markdown(f"""
                    <div style='background:{bg_color};border-radius:10px;padding:15px;margin-bottom:15px;border:1px solid rgba(255,255,255,0.1)'>
                        <h4 style='margin-top:0'>Senaryo 1: Pullback</h4>
                        <b>Plan Durumu:</b> {pb_oncelik}<br>
                        <b>Hedefler:</b> Giriş: {pb_entry}₺ | Stop: {pb_stop}₺ | TP1: {pb_tp1}₺<br><br>
                        <b>Gerçekleşen Durum:</b> {skor_pb['durum']}<br>
                        <b>Detay:</b> {skor_pb['mesaj']}<br>
                        <b style='color:{"#4ade80" if skor_pb['kar'] > 0 else "#f87171"}'>Kâr/Zarar: %{skor_pb['kar']:.2f}</b>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.warning("Pullback senaryosu o tarih için matematiksel olarak geçersizdi.")
                    
                if skor_bo:
                    bg_color = "rgba(74, 222, 128, 0.1)" if "Başarılı" in skor_bo['durum'] else ("rgba(248, 113, 113, 0.1)" if "Başarısız" in skor_bo['durum'] else "rgba(250, 204, 21, 0.1)")
                    st.markdown(f"""
                    <div style='background:{bg_color};border-radius:10px;padding:15px;margin-bottom:15px;border:1px solid rgba(255,255,255,0.1)'>
                        <h4 style='margin-top:0'>Senaryo 2: Breakout</h4>
                        <b>Plan Durumu:</b> {bo_oncelik}<br>
                        <b>Tetikleyici:</b> {bo_trigger}₺ üstü kapanış<br>
                        <b>Hedefler:</b> Giriş: {bo_entry}₺ | Stop: {bo_stop}₺ | TP1: {bo_tp1}₺<br><br>
                        <b>Gerçekleşen Durum:</b> {skor_bo['durum']}<br>
                        <b>Detay:</b> {skor_bo['mesaj']}<br>
                        <b style='color:{"#4ade80" if skor_bo['kar'] > 0 else "#f87171"}'>Kâr/Zarar: %{skor_bo['kar']:.2f}</b>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.warning("Breakout senaryosu o tarih için matematiksel olarak geçersizdi.")
