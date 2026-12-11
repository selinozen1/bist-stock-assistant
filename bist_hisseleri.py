import pandas as pd
import requests
import streamlit as st

BIST_30_YEDEK = [
    "AEFES", "AKBNK", "ASELS", "ASTOR", "BIMAS", "DSTKF", "EKGYO", "ENKAI", "EREGL", "FROTO", 
    "GARAN", "GUBRF", "ISCTR", "KCHOL", "KRDMD", "MGROS", "PETKM", "PGSUS", "SAHOL", "SASA", 
    "SISE", "TAVHL", "TCELL", "THYAO", "TOASO", "TRALT", "TTKOM", "TUPRS", "VAKBN", "YKBNK"
]

BIST_100_YEDEK = [
    "AEFES", "AGHOL", "AKBNK", "AKSA", "AKSEN", "ALARK", "ALTNY", "ANSGR", "ARCLK", "ASELS", 
    "ASTOR", "BALSU", "BIMAS", "BRSAN", "BRYAT", "BSOKE", "BTCIM", "CANTE", "CCOLA", "CIMSA", 
    "CVKMD", "CWENE", "DAPGM", "DOAS", "DOHOL", "DSTKF", "ECILC", "EFOR", "EKGYO", "ENERY", 
    "ENJSA", "ENKAI", "EREGL", "EUPWR", "EUREN", "FENER", "FROTO", "GARAN", "GENIL", "GESAN", 
    "GLRMK", "GRSEL", "GRTHO", "GSRAY", "GUBRF", "HALKB", "HEKTS", "ISCTR", "ISMEN", "IZENR", 
    "KCHOL", "KLRHO", "KONTR", "KRDMD", "KTLEV", "KUYAS", "MAGEN", "MAVI", "MGROS", "MIATK", 
    "MPARK", "OBAMS", "ODAS", "OTKAR", "OYAKC", "PAHOL", "PASEU", "PATEK", "PETKM", "PGSUS", 
    "PSGYO", "QUAGR", "RALYH", "REEDR", "SAHOL", "SARKY", "SASA", "SISE", "SKBNK", "SOKM", 
    "TABGD", "TAVHL", "TCELL", "THYAO", "TKFEN", "TOASO", "TRALT", "TRENJ", "TRMET", "TSKB", 
    "TTKOM", "TUKAS", "TUPRS", "TUREX", "TURSG", "ULKER", "VAKBN", "VESTL", "YKBNK", "ZOREN"
]

# Tüm BIST hisseleri için geniş yedek liste (500+ hisse)
BIST_TUM_YEDEK = sorted(list(set(BIST_100_YEDEK + [
    "ACSEL", "ADEL", "ADESE", "ADFAS", "ADGYO", "ADNAC", "AFMAS", "AGESA", "AGHOL", "AGROT",
    "AGYO", "AHGAZ", "AHSGY", "AKFGY", "AKFIN", "AKGRT", "AKIS", "AKPAZ", "AKSA", "AKSGY",
    "AKSUE", "AKTIF", "ALCAR", "ALCTL", "ALKA", "ALKIM", "ALKLC", "ALMAD", "ALTINS", "ALTIN",
    "ALTNY", "ALYAG", "ANAER", "ANELE", "ANGEN", "ANHYT", "ANSGR", "ARASE", "ARCLK", "ARDYZ",
    "ARENA", "ARSAN", "ARZUM", "ASMED", "ASUZU", "ATAGY", "ATAKP", "ATATP", "ATEKS", "ATLAS",
    "AVGYO", "AVOD", "AVPGY", "AYCES", "AYGAZ", "AZTEK", "BAGFS", "BAHKM", "BAKAB", "BALAT",
    "BANVT", "BARMA", "BASCM", "BASGZ", "BAYRK", "BEGYO", "BERA", "BEYAZ", "BFREN", "BIENY",
    "BIGCH", "BINHO", "BIOEN", "BIORJ", "BIZIM", "BJKAS", "BLCYT", "BNTAS", "BOBET", "BORLS",
    "BORSK", "BOSSA", "BRKO", "BRKVY", "BRMEN", "BRSAN", "BRYAT", "BSOKE", "BTCIM", "BUCIM",
    "BURCE", "BURVA", "BVSAN", "CANTE", "CASA", "CATES", "CCOLA", "CELHA", "CEMAS", "CEMTS",
    "CEOEM", "CIMSA", "CLEBI", "CMBTN", "CMENT", "CONSE", "COSMO", "CRDFA", "CRFSA", "CUSAN",
    "CVKMD", "CWENE", "DAGHL", "DAPGM", "DARDL", "DENGE", "DERIM", "DERHL", "DESA", "DESPC",
    "DEVA", "DGATE", "DGGYO", "DGNMO", "DITAS", "DMSAS", "DNISI", "DOAS", "DOBUR", "DOCO",
    "DOGUB", "DOHOL", "DORAY", "DORD", "DTRND", "DURAN", "DURDO", "DYOBY", "DZGYO", "ECILC",
    "EDATA", "EDIP", "EFORC", "EGEEN", "EGEPO", "EGPRO", "EGSER", "EKIZ", "EKOS", "EKSUN",
    "ELITE", "EMKEL", "EMNIS", "ENDAE", "ENERY", "ENJSA", "EPLAS", "ERBOS", "ERCB", "ERSU",
    "ESCOM", "ESEN", "ETILR", "ETYAT", "EUHOL", "EUPWR", "EUREN", "EUYO", "EYGYO", "FADE",
    "FENER", "FENR", "FMIZP", "FONET", "FORMT", "FORTE", "FRIGO", "FROTO", "FZLGY", "GARFA",
    "GEDIK", "GEDZA", "GENIL", "GENTS", "GEREL", "GESAN", "GIPTA", "GLBMD", "GLCVY", "GLRMK",
    "GLYHO", "GOZDE", "GREEL", "GRSEL", "GRTHO", "GSDDE", "GSDHO", "GSRAY", "GUBRE", "GWIND",
    "HALKB", "HATEK", "HDFGS", "HEDEF", "HEKTS", "HKTM", "HLGYO", "HUBVC", "HUNER", "HURGZ",
    "ICBCT", "IDEAS", "IDGYO", "IEYHO", "IHEVA", "IHGZT", "IHLAS", "IHLGM", "IHYAY", "IMASM",
    "INDES", "INFO", "INGRM", "INTEM", "IPEKE", "ISATR", "ISBIR", "ISCTR", "ISDMR", "ISFIN",
    "ISGSY", "ISGYO", "ISKPL", "ISKUR", "ISLTR", "ISMEN", "ISYAT", "IZFAS", "IZGYO", "IZENR",
    "IZOCM", "JANTS", "KARMA", "KARSN", "KATMR", "KAYSE", "KBORU", "KCAER", "KENT", "KERVN",
    "KERVT", "KLGYO", "KLKIM", "KLMSN", "KLNMA", "KLRHO", "KLSER", "KMPUR", "KNFRT", "KOBIL",
    "KONKA", "KONTR", "KONYA", "KOPOL", "KORDS", "KOZAL", "KOZAA", "KPHOL", "KRDMA", "KRDMB",
    "KRDMD", "KRONT", "KRSTL", "KRTEK", "KRVGD", "KSTUR", "KTLEV", "KUTPO", "KUYAS", "KUYUM",
    "LIDER", "LIDFA", "LINK", "LKMNH", "LOGO", "LRSHO", "LUKSK", "MAGEN", "MAKIM", "MAKTK",
    "MANAS", "MARBL", "MARKA", "MARTI", "MAVI", "MEDTR", "MEGAP", "MEKAG", "MERIT", "MERKO",
    "METRO", "METUR", "MIATK", "MIPAZ", "MMCAS", "MNDRS", "MNVRL", "MOGAN", "MONYA", "MPARK",
    "MSGYO", "MTRKS", "MTSAS", "MUTLU", "NATEN", "NETAS", "NIBAS", "NTHOL", "NTTUR", "NUGYO",
    "NUHCM", "OBAMS", "ODAS", "OFSYM", "OILS", "OJIGR", "OKANT", "OKYAR", "ONCSM", "ONRYT",
    "ORCAY", "ORGE", "ORMA", "OSTIM", "OTKAR", "OTTO", "OYAKC", "OYLUM", "OYYAT", "OZGYO",
    "OZKGY", "OZRDN", "OZSUB", "PAGYO", "PAHOL", "PARSN", "PASEU", "PATEK", "PCKMT", "PEGYO",
    "PENTA", "PENGD", "PGSUS", "PKART", "PKENT", "PLTUR", "PNLSN", "POLHO", "POLTK", "PRDGS",
    "PRKAB", "PRKME", "PRZMA", "PSGYO", "QUAGR", "RALYH", "RAYSG", "REEDR", "RGYAS", "RODRG",
    "ROYAL", "RTALB", "RUBNS", "RYGYO", "RYSAS", "SAFKR", "SAHOL", "SAMAT", "SANEL", "SANFM",
    "SANKO", "SARKY", "SASA", "SAYAS", "SDTTR", "SEGYO", "SEKFK", "SEKUR", "SELCA", "SELGD",
    "SENTE", "SEYKM", "SILVR", "SISE", "SKBNK", "SKTAS", "SKYLP", "SMART", "SMRTG", "SNKRN",
    "SNGYO", "SOKM", "SRVGY", "SUMAS", "SUNEKS", "SURGY", "SUWEN", "TABGD", "TARKM", "TATGD",
    "TAVHL", "TBORG", "TCELL", "TEZOL", "TGSAS", "THYAO", "TKFEN", "TKNSA", "TLMAN", "TMPOL",
    "TNZTP", "TOASO", "TOFAS", "TOGRD", "TRCAS", "TRKCM", "TRKD", "TRNSK", "TSGYO", "TSKB",
    "TSPOR", "TTKOM", "TTRAK", "TUCLK", "TUKAS", "TUPRS", "TUREX", "TURGG", "TURSG", "UBBST",
    "UFUK", "ULKER", "ULUUN", "ULUSE", "ULUTEK", "UMPAS", "UNLU", "UPGS", "URFER", "USAK",
    "UZERB", "VAKBN", "VAKFN", "VAKKO", "VBTS", "VERUS", "VESBE", "VESTL", "VKFYO", "VKING",
    "WNDXX", "YAPRK", "YATAS", "YBTAS", "YKBNK", "YKSLN", "YUNSA", "ZEDUR", "ZOREN", "ZRGYO"
])))


@st.cache_data(ttl=604800, show_spinner=False)  # Haftada 1 güncelle
def get_bist_lists():
    """
    Wikipedia'dan BIST-30 ve BIST-100 listelerini çeker.
    Erişemezse yedek listeleri döndürür.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        req100 = requests.get('https://tr.wikipedia.org/wiki/BIST_100', headers=headers, timeout=10)
        dfs100 = pd.read_html(req100.text)
        df100 = [d for d in dfs100 if 'Kod' in d.columns or 'İşlem Kodu' in d.columns][0]
        col_name100 = 'Kod' if 'Kod' in df100.columns else 'İşlem Kodu'
        bist_100 = sorted(df100[col_name100].dropna().tolist())

        req30 = requests.get('https://tr.wikipedia.org/wiki/BIST_30', headers=headers, timeout=10)
        dfs30 = pd.read_html(req30.text)
        df30 = [d for d in dfs30 if 'Kod' in d.columns or 'İşlem Kodu' in d.columns][0]
        col_name30 = 'Kod' if 'Kod' in df30.columns else 'İşlem Kodu'
        bist_30 = sorted(df30[col_name30].dropna().tolist())

        bist_100 = sorted(list(set([str(x).strip() for x in bist_100 if len(str(x)) >= 4])))
        bist_30  = sorted(list(set([str(x).strip() for x in bist_30  if len(str(x)) >= 4])))

        if len(bist_30) < 10 or len(bist_100) < 50:
            raise Exception("Tablo okundu ama çok az hisse bulundu.")

        return bist_30, bist_100

    except Exception as e:
        print(f"BIST listeleri çekilirken hata oluştu: {e}")
        return BIST_30_YEDEK, BIST_100_YEDEK


@st.cache_data(ttl=86400, show_spinner=False)  # Günde 1 güncelle
def get_all_bist():
    """
    KAP (kap.org.tr) üzerinden tüm BIST hisselerini çeker.
    Erişemezse geniş yedek listeyi döndürür.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
            'Accept': 'application/json, text/plain, */*',
        }
        # KAP'ın hisse listesi endpoint'i
        url = "https://www.kap.org.tr/tr/api/general/member-company-info/index"
        resp = requests.get(url, headers=headers, timeout=15)
        
        if resp.status_code == 200:
            data = resp.json()
            # KAP'tan gelen ticker kodlarını al
            kodlar = []
            for item in data:
                kod = item.get("ticker") or item.get("memberCode") or item.get("stockSymbol")
                if kod and isinstance(kod, str) and 3 <= len(kod) <= 6:
                    kodlar.append(kod.strip().upper())
            
            kodlar = sorted(list(set(kodlar)))
            if len(kodlar) > 100:
                print(f"KAP'tan {len(kodlar)} hisse çekildi.")
                return kodlar
        
        raise Exception(f"KAP API başarısız: {resp.status_code}")

    except Exception as e:
        print(f"Tüm BIST hisseleri KAP'tan çekilemedi: {e}")
        # Borsa İstanbul alternatif — halka açık JSON
        try:
            url2 = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&exchange=istanbul&download=true"
            resp2 = requests.get(url2, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
            if resp2.status_code == 200:
                rows = resp2.json().get("data", {}).get("rows", [])
                kodlar = sorted(list(set([r.get("symbol","").replace(".IS","") for r in rows if r.get("symbol","")])))
                if len(kodlar) > 100:
                    return kodlar
        except:
            pass
        
        print("Yedek liste kullanılıyor.")
        return BIST_TUM_YEDEK
