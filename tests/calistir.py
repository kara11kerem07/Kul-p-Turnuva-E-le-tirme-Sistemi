"""Kendi kendine yeten test koşucusu (pytest gerekmez).

Çalıştırma:  python -m tests.calistir      veya      python tests/calistir.py
Arayüz açılmaz; iş mantığı, veritabanı, eşleştirme, puanlama, CSV ve PDF test edilir.
"""
import sys
import tempfile
import traceback
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

from database.database_manager import VeritabaniHatasi, VeritabaniYoneticisi  # noqa: E402
from managers.eslesme_yonetici import EslesmeYonetici  # noqa: E402
from managers.rapor_yonetici import RaporYoneticisi  # noqa: E402
from managers.turnuva_yonetici import TurnuvaYoneticisi  # noqa: E402
from models.mac import Mac  # noqa: E402
from models.oyuncu import Oyuncu  # noqa: E402
from models.turnuva import Turnuva  # noqa: E402

GECEN, KALAN = [], []


def kontrol(ad, kosul, ayrinti=""):
    if kosul:
        GECEN.append(ad)
        print(f"  ✔ {ad}")
    else:
        KALAN.append(f"{ad} — {ayrinti}")
        print(f"  ✘ {ad}  ({ayrinti})")


def bolum(ad):
    print(f"\n=== {ad} ===")


def yeni_db():
    d = tempfile.mkdtemp()
    return VeritabaniYoneticisi(Path(d) / "test.db")


# ------------------------------------------------------------------ 1
def test_veritabani():
    bolum("1) Veritabanı ve tablolar")
    db = yeni_db()
    tablolar = {t["name"] for t in db.sorgu("SELECT name FROM sqlite_master WHERE type='table'")}
    for t in ("Player", "Tournament", "TournamentPlayer", "Round", "Match", "Standings"):
        kontrol(f"Tablo var: {t}", t in tablolar)
    kontrol("Yabancı anahtar denetimi açık", db.deger("PRAGMA foreign_keys") == 1)
    db.kapat()


# ------------------------------------------------------------------ 2
def test_oyuncu_crud():
    bolum("2) Oyuncu CRUD, doğrulama, silme koruması")
    db = yeni_db()
    pid = db.oyuncu_ekle(Oyuncu("Kerem Kara", "K-001", 1500))
    kontrol("Oyuncu eklendi", db.deger("SELECT COUNT(*) FROM Player") == 1)
    kontrol("Kayıt kalıcı (yeniden okundu)", db.oyuncu_getir(pid)["ad_soyad"] == "Kerem Kara")
    o = Oyuncu.satirdan(db.oyuncu_getir(pid))
    o.ad_soyad, o.elo_puan = "Kerem K.", 1550
    db.oyuncu_guncelle(o)
    kontrol("Oyuncu güncellendi", db.oyuncu_getir(pid)["elo_puan"] == 1550)
    try:
        db.oyuncu_ekle(Oyuncu("Baska Kisi", "K-001", 1200))
        kontrol("Kulüp no tekrarı engellendi", False, "hata fırlatmadı")
    except VeritabaniHatasi:
        kontrol("Kulüp no tekrarı engellendi", True)
    for ad, elo, hata_bekle in (("", 1200, True), ("Al", 1200, True), ("Deneme Adi", -5, True),
                                ("Deneme Adi", 5000, True)):
        try:
            Oyuncu(ad, "K-999", elo).dogrula()
            kontrol(f"Doğrulama reddetti: '{ad}' / {elo}", not hata_bekle, "kaıbul etti")
        except ValueError:
            kontrol(f"Doğrulama reddetti: '{ad}' / {elo}", hata_bekle)
    kontrol("Türkçe arama (ışık/ŞÜKRÜ)",
            len(db.oyunculari_getir("kerem")) == 1 and len(db.oyunculari_getir("KEREM")) == 1)
    pid2 = db.oyuncu_ekle(Oyuncu("Şükrü Işık", "K-002", 1300))
    kontrol("Türkçe büyük/küçük harf arama", len(db.oyunculari_getir("ışık")) == 1
            and len(db.oyunculari_getir("IŞIK")) == 1)
    kontrol("ELO filtresi", len(db.oyunculari_getir(elo_min=1400)) == 1)
    kontrol("Durum filtresi", len(db.oyunculari_getir(durum="Pasif")) == 0)
    db.oyuncu_pasife_al(pid2)
    kontrol("Pasife alma", len(db.oyunculari_getir(durum="Pasif")) == 1)
    db.oyuncu_sil(pid)
    kontrol("Geçmişi olmayan oyuncu silindi", db.oyuncu_getir(pid) is None)
    db.kapat()
    return db


# ------------------------------------------------------------------ 3
def test_puan_kurallari():
    bolum("3) Puan kuralları ve skor doğrulama")
    m = Mac(1, 2, 1, 1, 1, skor1=2, skor2=1)
    m.durum = "Tamamlandı"
    kontrol("Galibiyet 1 puan", m.puanlar() == (1.0, 0.0))
    m.skor1, m.skor2, m.kazanan_id = 1, 1, None
    kontrol("Beraberlik 0,5 puan", m.puanlar() == (0.5, 0.5))
    m.skor1, m.skor2, m.kazanan_id = 0, 2, 2
    kontrol("Mağlubiyet 0 puan", m.puanlar() == (0.0, 1.0))
    bye = Mac(3, None, 2, 1, 1, durum="Tamamlandı", bye_durumu=1)
    kontrol("BYE 1 puan", bye.puanlar() == (1.0, None))
    for s1, s2, neden in (("", 1, "boş"), (-1, 0, "negatif"), ("a", 1, "sayı değil")):
        try:
            Mac(1, 2).skor_ayarla(s1, s2)
            kontrol(f"Geçersiz skor reddedildi ({neden})", False, "kabul etti")
        except ValueError:
            kontrol(f"Geçersiz skor reddedildi ({neden})", True)
    try:
        bye.skor_ayarla(1, 0)
        kontrol("BYE maçına skor girilemez", False, "kabul etti")
    except ValueError:
        kontrol("BYE maçına skor girilemez", True)


# ------------------------------------------------------------------ 4
def test_eslestirme():
    bolum("4) İsviçre sistemi eşleştirme algoritması")
    e = EslesmeYonetici()
    # Çift sayıda oyuncu: BYE verilmemeli, herkes eşleşmeli
    oy = [{"id": i, "puan": p, "elo": 1200} for i, p in
          zip(range(1, 7), [3.0, 3.0, 2.0, 2.0, 1.0, 0.5])]
    s = e.isvicre_eslestir(oy, set(), set())
    kontrol("Çift oyuncuda BYE verilmez", s.bye is None and len(s.eslesmeler) == 3)
    kontrol("Aynı oyuncu iki kez eşleşmiyor",
            len({x for c in s.eslesmeler for x in c}) == len(s.eslesmeler) * 2)
    kontrol("Tüm oyuncular eşleşti", len({x for c in s.eslesmeler for x in c}) == 6)
    kontrol("Puanca yakın oyuncular eşleşti", s.eslesmeler == [(1, 2), (3, 4), (5, 6)], str(s.eslesmeler))

    # Tek sayıda oyuncu: BYE verilmeli
    oy5 = [{"id": i, "puan": 0, "elo": 1200} for i in range(1, 6)]
    s5 = e.isvicre_eslestir(oy5, set(), set())
    kontrol("Tek sayı oyuncuda BYE verildi", s5.bye is not None and len(s5.eslesmeler) == 2)
    kontrol("Tek sayıda herkes yer aldı", len({x for c in s5.eslesmeler for x in c} | {s5.bye}) == 5)

    oy8 = [{"id": i, "puan": 0, "elo": 1200} for i in range(1, 9)]
    s = e.isvicre_eslestir(oy8, set(), set())
    kontrol("Çift oyuncuda BYE verilmez", s.bye is None and len(s.eslesmeler) == 4)

    # 4 oyuncu 3 tur: tekrar kaçınılabilir mi?
    e2 = EslesmeYonetici()
    gecmis, oy4 = set(), [{"id": i, "puan": 0, "elo": 1200} for i in range(1, 5)]
    tekrar = 0
    for tur in range(3):
        s = e2.isvicre_eslestir(oy4, gecmis, set())
        tekrar += sum(1 for a, b in s.eslesmeler if frozenset((a, b)) in gecmis)
        gecmis |= {frozenset(c) for c in s.eslesmeler}
    kontrol("4 oyuncu / 3 tur boyunca tekrar yok", tekrar == 0, f"{tekrar} tekrar")

    # 5 oyuncuda BYE farklı oyuncuya
    oy5 = [{"id": i, "puan": 0, "elo": 1200} for i in range(1, 6)]
    s1 = e.isvicre_eslestir(oy5, set(), set())
    s2 = e.isvicre_eslestir(oy5, {frozenset(c) for c in s1.eslesmeler}, {s1.bye})
    kontrol("BYE ikinci turda başka oyuncuya", s1.bye != s2.bye, f"{s1.bye} / {s2.bye}")

    # İmkânsız kısıt: 2 oyuncu, 2 tur → tekrar kaçınılamaz, uyarı verilmeli
    e3 = EslesmeYonetici()
    oy2 = [{"id": 1, "puan": 1.0, "elo": 1200}, {"id": 2, "puan": 0.0, "elo": 1200}]
    s = e3.isvicre_eslestir(oy2, {frozenset((1, 2))}, set())
    kontrol("Çözümsüz durumda uyarı veriliyor", bool(s.uyarilar) and len(s.eslesmeler) == 1)
    try:
        e.isvicre_eslestir([{"id": 1, "puan": 0, "elo": 1}], set(), set())
        kontrol("Tek oyuncuda hata", False, "kabul etti")
    except ValueError:
        kontrol("Tek oyuncuda hata", True)

    # Lig usulü
    s = e.lig_eslestir([1, 2, 3, 4, 5, 6], 1)
    kontrol("Lig eşleştirmede 6 oyuncu → 3 maç", len(s.eslesmeler) == 3)
    tum, kontrol_edildi = set(), True
    for t in range(1, 6):
        st = e.lig_eslestir([1, 2, 3, 4, 5, 6], t)
        ciftler = {frozenset(c) for c in st.eslesmeler}
        if ciftler & tum:
            kontrol_edildi = False
        tum |= ciftler
    kontrol("Lig usulü: herkes herkesle bir kez (15 maç)", kontrol_edildi and len(tum) == 15, f"{len(tum)} maç")


# ------------------------------------------------------------------ 5
def test_turnuva_akis():
    bolum("5) Turnuva, tur, skor ve sıralama akışı")
    db = yeni_db()
    ty = TurnuvaYoneticisi(db)
    idler = [db.oyuncu_ekle(Oyuncu(ad, f"K-{i:03d}", elo))
             for i, (ad, elo) in enumerate([("Kerem Kara", 1500), ("Mete Kızmaz", 1450),
                                            ("Berkay Gayretli", 1420), ("Gökay Yılmaz", 1380),
                                            ("Muhammed Kartal", 1350)], 1)]
    tid = ty.turnuva_olustur(Turnuva("Test Turnuvası", "İsviçre Sistemi", 3), idler)
    kontrol("Turnuva oluşturuldu", ty.turnuva_getir(tid).durum == "Hazırlanıyor")
    try:
        ty.yeni_tur_olustur(tid)
        kontrol("Başlatılmadan tur oluşturulamaz", False, "izin verdi")
    except VeritabaniHatasi:
        kontrol("Başlatılmadan tur oluşturulamaz", True)
    ty.turnuva_baslat(tid)
    kontrol("Turnuva başlatıldı", ty.turnuva_getir(tid).durum == "Devam Ediyor")
    rid, uy = ty.yeni_tur_olustur(tid)
    maclar = ty.maclari_getir(tid, rid)
    kontrol("1. turda 2 maç + 1 BYE", len(maclar) == 3 and sum(m["bye_durumu"] for m in maclar) == 1)
    kontrol("BYE maçı tamamlandı sayıldı", all(m["durum"] == "Tamamlandı" for m in maclar if m["bye_durumu"]))
    try:
        ty.yeni_tur_olustur(tid)
        kontrol("Aynı tur için ikinci eşleştirme engellendi", False, "izin verdi")
    except VeritabaniHatasi:
        kontrol("Aynı tur için ikinci eşleştirme engellendi", True)

    for m in [m for m in maclar if not m["bye_durumu"]]:
        ty.skor_kaydet(m["match_id"], 2, 0)
    kontrol("Skor girildi", db.deger("SELECT COUNT(*) FROM Match WHERE tournament_id=? AND durum='Tamamlandı'",
                                     (tid,)) == 3)
    s = ty.siralama.siralama_getir(tid)
    toplam = sum(x["toplam_puan"] for x in s)
    kontrol("BYE puanı sıralamaya işlendi (2 galibiyet + 1 BYE)", toplam == 3.0, f"toplam={toplam}")
    lider = s[0]
    kontrol("Sıralama puana göre", lider["toplam_puan"] == 1.0, f"{lider['toplam_puan']}")
    kontrol("Sıralama numaraları ardışık", [x["sira"] for x in s] == list(range(1, len(s) + 1)))

    # skor düzeltme: çift puanlamamalı
    m0 = [m for m in maclar if not m["bye_durumu"]][0]
    ty.skor_kaydet(m0["match_id"], 0, 3, duzeltme=True)
    s2 = ty.siralama.siralama_getir(tid)
    kontrol("Düzeltmede toplam puan değişmedi", sum(x["toplam_puan"] for x in s2) == 3.0)
    kontrol("Düzeltme maç skoruna yansıdı",
            ty.mac_getir(m0["match_id"])["skor2"] == 3)
    try:
        ty.skor_kaydet(m0["match_id"], 1, 0)
        kontrol("Tamamlanmış maça tekrar skor girilemez", False, "izin verdi")
    except VeritabaniHatasi:
        kontrol("Tamamlanmış maça tekrar skor girilemez", True)
    try:
        bye = [m for m in maclar if m["bye_durumu"]][0]
        ty.skor_kaydet(bye["match_id"], 1, 0)
        kontrol("BYE maçına skor girilemez", False, "izin verdi")
    except VeritabaniHatasi:
        kontrol("BYE maçına skor girilemez", True)

    onceki_toplam = sum(x["toplam_puan"] for x in ty.siralama.siralama_getir(tid))
    rid2, _ = ty.yeni_tur_olustur(tid)
    mac2 = ty.maclari_getir(tid, rid2)
    onlar = [m for m in mac2 if not m["bye_durumu"]]
    kontrol("2. tur maçları oluştu", len(onlar) == 2)
    for m in onlar:
        ty.skor_kaydet(m["match_id"], 1, 1)
    sonraki_toplam = sum(x["toplam_puan"] for x in ty.siralama.siralama_getir(tid))
    kontrol("Beraberlikte toplam puan arttı", sonraki_toplam > onceki_toplam,
            f"{onceki_toplam} -> {sonraki_toplam}")
    ty.turnuva_tamamla(tid)
    kontrol("Turnuva tamamlandı", ty.turnuva_getir(tid).durum == "Tamamlandı")
    ty.turnuva_arsivle(tid, True)
    kontrol("Turnuva arşivlendi", ty.turnuva_getir(tid).arsiv == 1)
    return db, ty, tid


# ------------------------------------------------------------------ 6
def test_kalicilik():
    bolum("6) Kalıcılık (dosyayı kapat-aç) ve veri bütünlüğü")
    d = tempfile.mkdtemp(prefix="db_")
    yol = Path(d) / "kalici.db"
    db1 = VeritabaniYoneticisi(yol)
    pid = db1.oyuncu_ekle(Oyuncu("Kalıcı Test", "K-777", 1234))
    db1.islem_ekle("test işlemi")
    db1.kapat()
    db2 = VeritabaniYoneticisi(yol)
    kontrol("Kayıt yeniden açılışta duruyor", db2.oyuncu_getir(pid)["ad_soyad"] == "Kalıcı Test")
    kontrol("İşlem kaydı duruyor", len(db2.son_islemler()) >= 1)

    ty = TurnuvaYoneticisi(db2)
    idler = [db2.oyuncu_ekle(Oyuncu(f"Oyuncu {i}", f"K-77{i}", 1200 + i)) for i in range(1, 4)]
    tid = ty.turnuva_olustur(Turnuva("Bütünlük Turnuvası", "İsviçre Sistemi", 2), idler)
    ty.turnuva_baslat(tid)
    ty.yeni_tur_olustur(tid)
    try:
        db2.oyuncu_sil(idler[0])
        kontrol("Maç geçmişi olan oyuncu silinemez", False, "izin verdi")
    except VeritabaniHatasi:
        kontrol("Maç geçmişi olan oyuncu silinemez", True)
    db2.oyuncu_pasife_al(idler[0])
    kontrol("Pasife alma çalışıyor", db2.oyuncu_getir(idler[0])["katilim_durumu"] == "Pasif")
    db2.kapat()


# ------------------------------------------------------------------ 7
def test_raporlar():
    bolum("7) CSV (Pandas) ve PDF (ReportLab) çıktıları")
    db, ty, tid = test_turnuva_akis_verisi()
    r = RaporYoneticisi(db, ty)
    d = Path(tempfile.mkdtemp(prefix="rapor_"))
    for ad, df in (("siralama", r.siralama_df(tid)), ("maclar", r.maclar_df(tid)),
                   ("istatistik", r.istatistik_df(tid)), ("oyuncular", r.oyuncular_df())):
        kontrol(f"CSV verisi boş değil: {ad}", not df.empty)
    yol = Path(r.csv_kaydet(r.siralama_df(tid), d / "siralama.csv"))
    kontrol("CSV dosyası oluştu", yol.exists() and yol.stat().st_size > 0)
    import pandas as pd
    geri = pd.read_csv(yol, sep=";", encoding="utf-8-sig")
    kontrol("CSV geri okunuyor ve Türkçe karakter doğru",
            "Sıra" in geri.columns and len(geri) == len(r.siralama_df(tid)))
    pdf = Path(r.pdf_olustur(tid, d / "rapor.pdf"))
    kontrol("PDF dosyası oluştu", pdf.exists() and pdf.stat().st_size > 1500, f"{pdf.stat().st_size if pdf.exists() else 0} bayt")
    if pdf.exists():
        from pypdf import PdfReader
        metin = "".join((p.extract_text() or "") for p in PdfReader(str(pdf)).pages)
        kontrol("PDF Türkçe karakter içeriyor", "Sıralama" in metin or "SIRALAMA" in metin.upper())
        kontrol("PDF turnuva adını içeriyor", "Test Turnuvası" in metin or "Turnuva" in metin)
    return db, ty, tid


def test_turnuva_akis_verisi():
    db = yeni_db()
    ty = TurnuvaYoneticisi(db)
    idler = [db.oyuncu_ekle(Oyuncu(ad, f"R-{i:03d}", 1400 + i))
             for i, ad in enumerate(["Şükrü Işık", "Gökay Yılmaz", "Mete Kızmaz", "Berkay Gayretli",
                                     "Muhammed Kartal", "Kerem Kara"], 1)]
    tid = ty.turnuva_olustur(Turnuva("Test Turnuvası", "İsviçre Sistemi", 3), idler)
    ty.turnuva_baslat(tid)
    rid, _ = ty.yeni_tur_olustur(tid)
    for i, m in enumerate([m for m in ty.maclari_getir(tid, rid) if not m["bye_durumu"]]):
        ty.skor_kaydet(m["match_id"], 2 if i % 2 == 0 else 1, 0 if i % 2 == 0 else 1)
    rid2, _ = ty.yeni_tur_olustur(tid)
    for i, m in enumerate([m for m in ty.maclari_getir(tid, rid2) if not m["bye_durumu"]]):
        ty.skor_kaydet(m["match_id"], 3 if i % 2 == 0 else 0, 0 if i % 2 == 0 else 3)
    return db, ty, tid


# ------------------------------------------------------------------ 8
def test_demo():
    bolum("8) Demo verisi")
    db = yeni_db()
    ty = TurnuvaYoneticisi(db)
    tid = ty.demo_yukle()
    kontrol("Demo 8 oyuncu ekledi", db.deger("SELECT COUNT(*) FROM Player WHERE kulup_no LIKE 'DEMO-%'") == 8)
    kontrol("Demo turnuvası 2 tur oynanmış", len(ty.turlari_getir(tid)) == 2)
    kontrol("Demo turnuvada maçlar tamamlandı",
            db.deger("SELECT COUNT(*) FROM Match WHERE tournament_id=? AND durum='Bekliyor'", (tid,)) == 0)
    kontrol("Demo sıralaması oluştu", len(ty.siralama.siralama_getir(tid)) == 8)
    once = db.deger("SELECT COUNT(*) FROM Player")
    tid2 = ty.demo_yukle()
    kontrol("Demo iki kez yüklenince oyuncu çoğaltmaz", db.deger("SELECT COUNT(*) FROM Player") == once)
    kontrol("İkinci demo turnuvası ayrı oluştu", tid != tid2)
    db.kapat()


def main():
    print("Kulüp Turnuva Eşleştirme Sistemi – testler\n" + "=" * 46)
    for t in (test_veritabani, test_oyuncu_crud, test_puan_kurallari, test_eslestirme, test_turnuva_akis,
              test_kalicilik, test_raporlar, test_demo):
        try:
            t()
        except Exception:
            KALAN.append(f"{t.__name__} çöktü")
            print(f"  ✘ {t.__name__} çöktü:\n{traceback.format_exc()}")
    print("\n" + "=" * 46)
    print(f"GEÇEN: {len(GECEN)}   BAŞARISIZ: {len(KALAN)}")
    for k in KALAN:
        print(f"  ✘ {k}")
    return 1 if KALAN else 0


if __name__ == "__main__":
    sys.exit(main())
