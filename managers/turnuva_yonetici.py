"""Turnuva oluşturma, başlatma, tur/eşleştirme oluşturma, skor işleme ve tamamlama."""
import logging
from datetime import datetime

from database.database_manager import VeritabaniHatasi
from managers.eslesme_yonetici import EslesmeYonetici
from managers.siralama_yonetici import SiralamaYoneticisi
from models.mac import Mac
from models.oyuncu import Oyuncu
from models.turnuva import Turnuva

log = logging.getLogger(__name__)


class TurnuvaYoneticisi:
    def __init__(self, db):
        self.db = db
        self.eslesme = EslesmeYonetici()
        self.siralama = SiralamaYoneticisi(db)

    # ------------------------------------------------------------ turnuva
    def turnuva_olustur(self, turnuva: Turnuva, oyuncu_idler=()):
        turnuva.dogrula()
        with self.db.transaction():
            tid = self.db.calistir(
                "INSERT INTO Tournament(turnuva_adi,aciklama,turnuva_turu,baslangic_tarihi,toplam_tur,durum) "
                "VALUES(?,?,?,?,?,?)",
                (turnuva.turnuva_adi.strip(), turnuva.aciklama, turnuva.turnuva_turu, turnuva.baslangic_tarihi,
                 int(turnuva.toplam_tur), "Hazırlanıyor"))
            self._oyunculari_kaydet(tid, oyuncu_idler)
        turnuva.tournament_id = tid
        self.db.islem_ekle(f"Turnuva oluşturuldu: {turnuva.turnuva_adi}")
        return tid

    def turnuva_guncelle(self, turnuva: Turnuva, oyuncu_idler=None):
        turnuva.dogrula()
        mevcut = self.turnuva_getir(turnuva.tournament_id)
        with self.db.transaction():
            self.db.calistir("UPDATE Tournament SET turnuva_adi=?, aciklama=?, turnuva_turu=?, baslangic_tarihi=?, "
                             "toplam_tur=? WHERE tournament_id=?",
                             (turnuva.turnuva_adi.strip(), turnuva.aciklama, turnuva.turnuva_turu,
                              turnuva.baslangic_tarihi, int(turnuva.toplam_tur), turnuva.tournament_id))
            if oyuncu_idler is not None:
                if mevcut.durum != "Hazırlanıyor":
                    raise VeritabaniHatasi("Başlamış bir turnuvanın oyuncu listesi değiştirilemez.")
                self.db.calistir("DELETE FROM TournamentPlayer WHERE tournament_id=?", (turnuva.tournament_id,))
                self._oyunculari_kaydet(turnuva.tournament_id, oyuncu_idler)
        self.db.islem_ekle(f"Turnuva güncellendi: {turnuva.turnuva_adi}")

    def _oyunculari_kaydet(self, tid, oyuncu_idler):
        for pid in oyuncu_idler:
            elo = self.db.deger("SELECT elo_puan FROM Player WHERE player_id=?", (pid,))
            self.db.calistir("INSERT OR IGNORE INTO TournamentPlayer(tournament_id,player_id,baslangic_puani) "
                             "VALUES(?,?,?)", (tid, pid, elo or 0))

    def turnuva_sil(self, tid):
        t = self.turnuva_getir(tid)
        if t.durum != "Hazırlanıyor":
            raise VeritabaniHatasi("Yalnızca 'Hazırlanıyor' durumundaki turnuvalar silinebilir. "
                                   "Tamamlanan turnuvaları arşivleyebilirsiniz.")
        self.db.calistir("DELETE FROM Tournament WHERE tournament_id=?", (tid,))
        self.db.islem_ekle(f"Turnuva silindi: {t.turnuva_adi}")

    def turnuva_getir(self, tid) -> Turnuva:
        s = self.db.tek("SELECT * FROM Tournament WHERE tournament_id=?", (tid,))
        if not s:
            raise VeritabaniHatasi("Turnuva bulunamadı.")
        return Turnuva.satirdan(s)

    def turnuvalari_getir(self, arsiv_dahil=False):
        sql = "SELECT t.*, (SELECT COUNT(*) FROM TournamentPlayer tp WHERE tp.tournament_id=t.tournament_id) " \
              "AS oyuncu_sayisi, (SELECT COUNT(*) FROM Round r WHERE r.tournament_id=t.tournament_id) AS tur_sayisi " \
              "FROM Tournament t"
        if not arsiv_dahil:
            sql += " WHERE t.arsiv=0"
        return self.db.sorgu(sql + " ORDER BY t.tournament_id DESC")

    def turnuva_oyunculari(self, tid):
        return self.db.sorgu("SELECT p.* FROM TournamentPlayer tp JOIN Player p ON p.player_id=tp.player_id "
                             "WHERE tp.tournament_id=? ORDER BY p.elo_puan DESC", (tid,))

    def turnuva_baslat(self, tid):
        t = self.turnuva_getir(tid)
        if t.durum != "Hazırlanıyor":
            raise VeritabaniHatasi(f"Turnuva zaten '{t.durum}' durumunda.")
        oyuncular = self.turnuva_oyunculari(tid)
        aktif = [o for o in oyuncular if o["katilim_durumu"] == "Aktif"]
        if len(aktif) < 2:
            raise VeritabaniHatasi("Turnuvayı başlatmak için en az 2 aktif oyuncu seçilmelidir.")
        if t.turnuva_turu == "Lig Usulü":
            gereken = self.eslesme.lig_tur_sayisi(len(aktif))
            if t.toplam_tur != gereken:
                self.db.calistir("UPDATE Tournament SET toplam_tur=? WHERE tournament_id=?", (gereken, tid))
        with self.db.transaction():
            self.db.calistir("UPDATE Tournament SET durum='Devam Ediyor' WHERE tournament_id=?", (tid,))
            self.siralama.yeniden_hesapla(tid)
        self.db.islem_ekle(f"Turnuva başlatıldı: {t.turnuva_adi}")
        self.db.ayar_kaydet("aktif_turnuva", tid)

    def turnuva_tamamla(self, tid):
        t = self.turnuva_getir(tid)
        if t.durum != "Devam Ediyor":
            raise VeritabaniHatasi("Yalnızca devam eden turnuvalar tamamlanabilir.")
        bekleyen = self.db.deger("SELECT COUNT(*) FROM Match WHERE tournament_id=? AND durum='Bekliyor'", (tid,))
        if bekleyen:
            raise VeritabaniHatasi(f"Skoru girilmemiş {bekleyen} maç var. Önce tüm skorları girin.")
        with self.db.transaction():
            self.db.calistir("UPDATE Round SET durum='Tamamlandı' WHERE tournament_id=?", (tid,))
            self.db.calistir("UPDATE Tournament SET durum='Tamamlandı' WHERE tournament_id=?", (tid,))
        self.db.islem_ekle(f"Turnuva tamamlandı: {t.turnuva_adi}")

    def turnuva_arsivle(self, tid, arsiv=True):
        t = self.turnuva_getir(tid)
        if arsiv and t.durum != "Tamamlandı":
            raise VeritabaniHatasi("Yalnızca tamamlanan turnuvalar arşivlenebilir.")
        self.db.calistir("UPDATE Tournament SET arsiv=? WHERE tournament_id=?", (1 if arsiv else 0, tid))
        self.db.islem_ekle(f"Turnuva {'arşivlendi' if arsiv else 'arşivden çıkarıldı'}: {t.turnuva_adi}")

    # ------------------------------------------------------------ turlar
    def turlari_getir(self, tid):
        return self.db.sorgu("SELECT * FROM Round WHERE tournament_id=? ORDER BY tur_no", (tid,))

    def son_tur(self, tid):
        return self.db.tek("SELECT * FROM Round WHERE tournament_id=? ORDER BY tur_no DESC LIMIT 1", (tid,))

    def yeni_tur_olustur(self, tid):
        """Bir sonraki turu oluşturur, eşleştirmeleri yapar ve maçları kaydeder. (round_id, uyarılar) döner."""
        t = self.turnuva_getir(tid)
        if t.durum == "Hazırlanıyor":
            raise VeritabaniHatasi("Turnuva başlatılmadan tur oluşturulamaz.")
        if t.durum == "Tamamlandı":
            raise VeritabaniHatasi("Tamamlanmış turnuvaya yeni tur eklenemez.")
        son = self.son_tur(tid)
        if son:
            bekleyen = self.db.deger("SELECT COUNT(*) FROM Match WHERE round_id=? AND durum='Bekliyor'",
                                     (son["round_id"],))
            if bekleyen:
                raise VeritabaniHatasi(f"{son['tur_no']}. turun eşleştirmesi zaten yapıldı ve {bekleyen} maçın skoru "
                                       "bekleniyor. Aynı tur için ikinci kez eşleştirme yapılamaz.")
        tur_no = (son["tur_no"] if son else 0) + 1
        if tur_no > t.toplam_tur:
            raise VeritabaniHatasi(f"Planlanan {t.toplam_tur} turun tamamı oynandı. Turnuvayı tamamlayabilirsiniz.")

        oyuncular = [o for o in self.turnuva_oyunculari(tid) if o["katilim_durumu"] == "Aktif"]
        if len(oyuncular) < 2:
            raise VeritabaniHatasi("Eşleştirme için turnuvada en az 2 aktif oyuncu olmalıdır.")
        if t.turnuva_turu == "Lig Usulü":
            tum = [o["player_id"] for o in self.turnuva_oyunculari(tid)]
            sonuc = self.eslesme.lig_eslestir(tum, tur_no)
            aktif_idler = {o["player_id"] for o in oyuncular}
            sonuc.eslesmeler = [(a, b) for a, b in sonuc.eslesmeler if a in aktif_idler and b in aktif_idler]
            if sonuc.bye not in aktif_idler:
                sonuc.bye = None
        else:
            puanlar = self.siralama.puan_haritasi(tid)
            girdi = [{"id": o["player_id"], "puan": puanlar.get(o["player_id"], 0.0), "elo": o["elo_puan"]}
                     for o in oyuncular]
            sonuc = self.eslesme.isvicre_eslestir(girdi, self.gecmis_ciftler(tid), self.bye_alanlar(tid))

        with self.db.transaction():
            rid = self.db.calistir("INSERT INTO Round(tournament_id,tur_no,baslangic_tarihi,durum) VALUES(?,?,?,?)",
                                   (tid, tur_no, datetime.now().strftime("%Y-%m-%d %H:%M"), "Devam Ediyor"))
            masa = 0
            for a, b in sonuc.eslesmeler:
                masa += 1
                self.db.calistir("INSERT INTO Match(round_id,tournament_id,oyuncu1_id,oyuncu2_id,masa_no) "
                                 "VALUES(?,?,?,?,?)", (rid, tid, a, b, masa))
            if sonuc.bye is not None:
                masa += 1
                self.db.calistir("INSERT INTO Match(round_id,tournament_id,oyuncu1_id,oyuncu2_id,masa_no,durum,"
                                 "bye_durumu,kazanan_id) VALUES(?,?,?,NULL,?,'Tamamlandı',1,?)",
                                 (rid, tid, sonuc.bye, masa, sonuc.bye))
            self.siralama.yeniden_hesapla(tid)
        self.db.islem_ekle(f"{t.turnuva_adi}: {tur_no}. tur eşleştirildi ({len(sonuc.eslesmeler)} maç)")
        for u in sonuc.uyarilar:
            log.warning(u)
        return rid, sonuc.uyarilar

    def gecmis_ciftler(self, tid):
        return {frozenset((m["oyuncu1_id"], m["oyuncu2_id"])) for m in self.db.sorgu(
            "SELECT oyuncu1_id, oyuncu2_id FROM Match WHERE tournament_id=? AND oyuncu2_id IS NOT NULL", (tid,))}

    def bye_alanlar(self, tid):
        return {r["oyuncu1_id"] for r in self.db.sorgu(
            "SELECT oyuncu1_id FROM Match WHERE tournament_id=? AND bye_durumu=1", (tid,))}

    # ------------------------------------------------------------ maçlar ve skor
    def maclari_getir(self, tid, round_id=None, sadece_bekleyen=False):
        sql = ("SELECT m.*, r.tur_no, p1.ad_soyad AS ad1, p2.ad_soyad AS ad2, "
               "COALESCE(s1.toplam_puan,0) AS puan1, COALESCE(s2.toplam_puan,0) AS puan2 FROM Match m "
               "JOIN Round r ON r.round_id=m.round_id JOIN Player p1 ON p1.player_id=m.oyuncu1_id "
               "LEFT JOIN Player p2 ON p2.player_id=m.oyuncu2_id "
               "LEFT JOIN Standings s1 ON s1.player_id=m.oyuncu1_id AND s1.tournament_id=m.tournament_id "
               "LEFT JOIN Standings s2 ON s2.player_id=m.oyuncu2_id AND s2.tournament_id=m.tournament_id "
               "WHERE m.tournament_id=?")
        p = [tid]
        if round_id:
            sql += " AND m.round_id=?"
            p.append(round_id)
        if sadece_bekleyen:
            sql += " AND m.durum='Bekliyor'"
        return self.db.sorgu(sql + " ORDER BY r.tur_no, m.masa_no", p)

    def mac_getir(self, match_id):
        return self.db.tek("SELECT m.*, r.tur_no, p1.ad_soyad AS ad1, p2.ad_soyad AS ad2 FROM Match m "
                           "JOIN Round r ON r.round_id=m.round_id JOIN Player p1 ON p1.player_id=m.oyuncu1_id "
                           "LEFT JOIN Player p2 ON p2.player_id=m.oyuncu2_id WHERE m.match_id=?", (match_id,))

    def skor_kaydet(self, match_id, skor1, skor2, duzeltme=False):
        """Skoru kaydeder ve sıralamayı yeniden hesaplar.
        Tamamlanmış maç yalnızca duzeltme=True ile değiştirilebilir; puanlar sıfırdan hesaplandığı için
        eski sonucun etkisi geri alınır ve çift puanlama olmaz."""
        s = self.db.tek("SELECT * FROM Match WHERE match_id=?", (match_id,))
        if not s:
            raise VeritabaniHatasi("Maç bulunamadı.")
        t = self.turnuva_getir(s["tournament_id"])
        if t.durum == "Tamamlandı":
            raise VeritabaniHatasi("Tamamlanmış turnuvanın skorları değiştirilemez.")
        mac = Mac.satirdan(s)
        if mac.bye_mi:
            raise VeritabaniHatasi("BYE maçına skor girilemez; BYE alan oyuncuya otomatik 1 puan verilir.")
        if mac.tamamlandi and not duzeltme:
            raise VeritabaniHatasi("Bu maçın skoru zaten girildi. Değiştirmek için 'Skoru Düzelt' seçeneğini kullanın.")
        mac.skor_ayarla(skor1, skor2)
        with self.db.transaction():
            self.db.calistir("UPDATE Match SET skor1=?, skor2=?, kazanan_id=?, durum='Tamamlandı' WHERE match_id=?",
                             (mac.skor1, mac.skor2, mac.kazanan_id, match_id))
            self.siralama.yeniden_hesapla(mac.tournament_id)
            if not self.db.deger("SELECT COUNT(*) FROM Match WHERE round_id=? AND durum='Bekliyor'", (mac.round_id,)):
                self.db.calistir("UPDATE Round SET durum='Tamamlandı' WHERE round_id=?", (mac.round_id,))
        m = self.mac_getir(match_id)
        self.db.islem_ekle(f"Skor {'düzeltildi' if duzeltme else 'girildi'}: {m['ad1']} {mac.skor1} - "
                           f"{mac.skor2} {m['ad2']}")
        return mac

    # ------------------------------------------------------------ demo
    DEMO_OYUNCULAR = [("Kerem Kara", 1500), ("Mete Kızmaz", 1450), ("Berkay Gayretli", 1420),
                      ("Gökay Yılmaz", 1380), ("Muhammed Kartal", 1350), ("Ahmet Demir", 1320),
                      ("Mehmet Yılmaz", 1300), ("Ali Çelik", 1280)]

    def demo_yukle(self):
        """Demo oyuncuları (DEMO-xx kulüp no) ve örnek turnuva ekler. Mevcut kayıtlara dokunmaz."""
        idler = []
        for i, (ad, elo) in enumerate(self.DEMO_OYUNCULAR, 1):
            no = f"DEMO-{i:02d}"
            pid = self.db.deger("SELECT player_id FROM Player WHERE kulup_no=?", (no,))
            if pid is None:
                pid = self.db.oyuncu_ekle(Oyuncu(ad, no, elo))
            idler.append(pid)
        adet = self.db.deger("SELECT COUNT(*) FROM Tournament WHERE turnuva_adi LIKE 'Demo Kulüp Satranç Turnuvası%'")
        ad = "Demo Kulüp Satranç Turnuvası" + (f" ({adet + 1})" if adet else "")
        tid = self.turnuva_olustur(Turnuva(ad, "İsviçre Sistemi", 4, "Örnek verilerle oluşturulmuş demo turnuva."),
                                   idler)
        self.turnuva_baslat(tid)
        # İlk iki tur oynanmış olarak gelir; kullanıcı 3. turdan devam eder
        sonuclar = [(2, 0), (1, 1), (2, 1), (0, 2), (2, 1), (1, 2), (1, 1), (2, 0)]
        k = 0
        for _ in range(2):
            rid, _u = self.yeni_tur_olustur(tid)
            for m in self.maclari_getir(tid, rid, sadece_bekleyen=True):
                self.skor_kaydet(m["match_id"], *sonuclar[k % len(sonuclar)])
                k += 1
        self.db.islem_ekle("Demo verileri yüklendi")
        return tid
