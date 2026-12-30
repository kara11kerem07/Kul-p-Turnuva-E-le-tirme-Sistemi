"""Puan, galibiyet/mağlubiyet, averaj hesabı ve sıralama."""
from models.mac import Mac


class SiralamaYoneticisi:
    def __init__(self, db):
        self.db = db

    @staticmethod
    def hesapla(oyuncu_idler, maclar):
        """Tamamlanmış maçlardan oyuncu istatistiklerini sıfırdan hesaplar (saf fonksiyon).
        BYE: 1 puan verir; oynanan maç/galibiyet/averaja katılmaz."""
        ist = {pid: dict(toplam_puan=0.0, galibiyet=0, beraberlik=0, maglubiyet=0, averaj=0, oynanan_mac=0)
               for pid in oyuncu_idler}
        for m in maclar:
            mac = m if isinstance(m, Mac) else Mac.satirdan(m)
            if mac.bye_mi:
                if mac.oyuncu1_id in ist:
                    ist[mac.oyuncu1_id]["toplam_puan"] += mac.puanlar()[0]
                continue
            if not mac.tamamlandi:
                continue
            p1, p2 = mac.puanlar()
            for pid, puan, lehte, aleyhte in ((mac.oyuncu1_id, p1, mac.skor1, mac.skor2),
                                              (mac.oyuncu2_id, p2, mac.skor2, mac.skor1)):
                if pid not in ist:
                    continue
                s = ist[pid]
                s["toplam_puan"] += puan
                s["oynanan_mac"] += 1
                s["averaj"] += lehte - aleyhte
                if puan == 1.0:
                    s["galibiyet"] += 1
                elif puan == 0.5:
                    s["beraberlik"] += 1
                else:
                    s["maglubiyet"] += 1
        return ist

    @staticmethod
    def sirala_anahtari(s):
        # Öncelik: toplam puan > averaj > galibiyet > ELO > ad
        return (-s["toplam_puan"], -s["averaj"], -s["galibiyet"], -s.get("elo_puan", 0), s.get("ad_soyad", ""))

    def yeniden_hesapla(self, tournament_id):
        """Standings tablosunu maçlardan yeniden üretir. Skor düzeltmelerinde eski etkiler böylece geri alınır."""
        idler = [r["player_id"] for r in self.db.sorgu(
            "SELECT player_id FROM TournamentPlayer WHERE tournament_id=?", (tournament_id,))]
        maclar = self.db.sorgu("SELECT * FROM Match WHERE tournament_id=?", (tournament_id,))
        ist = self.hesapla(idler, maclar)
        with self.db.transaction():
            self.db.calistir("DELETE FROM Standings WHERE tournament_id=?", (tournament_id,))
            for pid, s in ist.items():
                self.db.calistir(
                    "INSERT INTO Standings(tournament_id,player_id,toplam_puan,galibiyet,beraberlik,maglubiyet,"
                    "averaj,oynanan_mac) VALUES(?,?,?,?,?,?,?,?)",
                    (tournament_id, pid, s["toplam_puan"], s["galibiyet"], s["beraberlik"], s["maglubiyet"],
                     s["averaj"], s["oynanan_mac"]))

    def siralama_getir(self, tournament_id):
        satirlar = self.db.sorgu(
            "SELECT s.*, p.ad_soyad, p.elo_puan, p.kulup_no FROM Standings s "
            "JOIN Player p ON p.player_id = s.player_id WHERE s.tournament_id=?", (tournament_id,))
        satirlar.sort(key=self.sirala_anahtari)
        for i, s in enumerate(satirlar, 1):
            s["sira"] = i
        return satirlar

    def puan_haritasi(self, tournament_id):
        return {s["player_id"]: s["toplam_puan"] for s in self.siralama_getir(tournament_id)}
