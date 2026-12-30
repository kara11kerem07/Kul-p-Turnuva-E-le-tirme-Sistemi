"""Ana Sayfa – Dashboard."""
from datetime import datetime

from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from ui.ortak import RENK, bos_etiket, buton, kart, tablo, tablo_doldur

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım",
         "Aralık"]


class DashboardSayfasi(QScrollArea):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setWidgetResizable(True)
        ic = QWidget()
        ic.setObjectName("icerik")
        self.setWidget(ic)
        lay = QVBoxLayout(ic)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(18)

        ust = QHBoxLayout()
        sol = QVBoxLayout()
        b = QLabel("Kulüp Turnuva Eşleştirme Sistemi")
        b.setObjectName("baslik")
        self.alt = QLabel()
        self.alt.setObjectName("altBaslik")
        sol.addWidget(b)
        sol.addWidget(self.alt)
        ust.addLayout(sol, 1)
        ust.addWidget(buton("＋ Yeni Turnuva", tiklama=lambda: app.git(2)))
        ust.addWidget(buton("🔀 Eşleştirmeye Git", "yesil", lambda: app.git(3)))
        lay.addLayout(ust)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.stat = {}
        tanim = [("oyuncu", "Toplam Oyuncu", "👥", RENK["mavi"]), ("aktif", "Aktif Oyuncu", "✅", RENK["yesil"]),
                 ("mac", "Tamamlanan Maç", "🎯", "#7C3AED"), ("devam", "Devam Eden Turnuva", "🏆", RENK["turuncu"]),
                 ("tur", "Toplam Tur", "🔁", "#0891B2"), ("lider", "En Yüksek Puanlı Oyuncu", "🥇", "#CA8A04")]
        for i, (k, ad, ikon, renk) in enumerate(tanim):
            f, l = kart()
            f.setStyleSheet(f"#kart {{ border-left: 5px solid {renk}; }}")
            e = QLabel(f"{ikon}  {ad}")
            e.setObjectName("statEtiket")
            d = QLabel("-")
            d.setObjectName("statDeger")
            d.setStyleSheet(f"color:{renk};")
            l.addWidget(e)
            l.addWidget(d)
            self.stat[k] = d
            grid.addWidget(f, i // 3, i % 3)
        lay.addLayout(grid)

        alt = QGridLayout()
        alt.setSpacing(14)
        self.kutular = {}
        for i, (k, ad, sut) in enumerate([
                ("top5", "Güncel Sıralama – İlk 5", ["Sıra", "Oyuncu", "Puan", "Averaj"]),
                ("maclar", "Son Oynanan Maçlar", ["Tur", "Oyuncu 1", "Skor", "Oyuncu 2"]),
                ("oyuncular", "Son Eklenen Oyuncular", ["Ad Soyad", "Kulüp No", "ELO", "Tarih"]),
                ("islem", "Son İşlemler", ["Zaman", "İşlem"])]):
            f, l = kart(ad)
            t = tablo(sut)
            t.setMinimumHeight(210)
            bos = bos_etiket("")
            l.addWidget(t)
            l.addWidget(bos)
            self.kutular[k] = (t, bos)
            alt.addWidget(f, i // 2, i % 2)
        lay.addLayout(alt)

        f, l = kart("Turnuva Durumu")
        self.durum = QLabel()
        self.durum.setWordWrap(True)
        l.addWidget(self.durum)
        lay.addWidget(f)
        lay.addStretch()

    def _kutu(self, k, satirlar, bos_mesaj, ortala=1):
        t, bos = self.kutular[k]
        tablo_doldur(t, satirlar, ortala)
        t.setVisible(bool(satirlar))
        bos.setText(bos_mesaj)
        bos.setVisible(not satirlar)

    def yenile(self):
        db, ty = self.app.db, self.app.ty
        tid = self.app.aktif_turnuva()
        simdi = datetime.now()
        tad = ty.turnuva_getir(tid).turnuva_adi if tid else "Aktif turnuva yok"
        self.alt.setText(f"Aktif turnuva: {tad}   ·   {simdi.day} {AYLAR[simdi.month - 1]} {simdi.year}   ·   "
                         f"Yönetici: {db.ayar_getir('yonetici', 'Kerem Kara')}")
        self.stat["oyuncu"].setText(str(db.deger("SELECT COUNT(*) FROM Player")))
        self.stat["aktif"].setText(str(db.deger("SELECT COUNT(*) FROM Player WHERE katilim_durumu='Aktif'")))
        self.stat["mac"].setText(str(db.deger("SELECT COUNT(*) FROM Match WHERE durum='Tamamlandı' AND bye_durumu=0")))
        self.stat["devam"].setText(str(db.deger("SELECT COUNT(*) FROM Tournament WHERE durum='Devam Ediyor'")))
        self.stat["tur"].setText(str(db.deger("SELECT COUNT(*) FROM Round")))

        sira = ty.siralama.siralama_getir(tid) if tid else []
        oynandi = any(s["oynanan_mac"] or s["toplam_puan"] for s in sira)
        self.stat["lider"].setText(f"{sira[0]['ad_soyad']} ({sira[0]['toplam_puan']:g})" if oynandi else "—")
        self.stat["lider"].setStyleSheet(self.stat["lider"].styleSheet() + "font-size:19px;")
        self._kutu("top5", [(s["sira"], s["ad_soyad"], f"{s['toplam_puan']:g}", s["averaj"]) for s in sira[:5]]
                   if oynandi else [], "Henüz skor girilmiş maç yok. Sıralama ilk skorlardan sonra oluşur.")
        maclar = db.sorgu("SELECT r.tur_no, p1.ad_soyad a1, p2.ad_soyad a2, m.skor1, m.skor2 FROM Match m "
                          "JOIN Round r ON r.round_id=m.round_id JOIN Player p1 ON p1.player_id=m.oyuncu1_id "
                          "JOIN Player p2 ON p2.player_id=m.oyuncu2_id WHERE m.durum='Tamamlandı' AND m.bye_durumu=0 "
                          "ORDER BY m.match_id DESC LIMIT 6")
        self._kutu("maclar", [(m["tur_no"], m["a1"], f"{m['skor1']} - {m['skor2']}", m["a2"]) for m in maclar],
                   "Henüz oynanmış maç yok.", 0)
        oy = db.sorgu("SELECT * FROM Player ORDER BY player_id DESC LIMIT 6")
        self._kutu("oyuncular", [(o["ad_soyad"], o["kulup_no"], o["elo_puan"], o["kayit_tarihi"]) for o in oy],
                   "Henüz oyuncu yok. Oyuncu Yönetimi'nden ekleyin veya Ayarlar'dan demo verisi yükleyin.")
        isl = db.son_islemler(6)
        self._kutu("islem", [(i["zaman"], i["mesaj"]) for i in isl], "Henüz işlem kaydı yok.", 9)

        if not tid:
            self.durum.setText("Henüz turnuva oluşturulmadı. 'Turnuva Yönetimi' sayfasından yeni bir turnuva "
                               "oluşturabilir veya Ayarlar sayfasından demo verileri yükleyebilirsiniz.")
        else:
            t = ty.turnuva_getir(tid)
            turlar = ty.turlari_getir(tid)
            bek = db.deger("SELECT COUNT(*) FROM Match WHERE tournament_id=? AND durum='Bekliyor'", (tid,))
            self.durum.setText(f"<b>{t.turnuva_adi}</b> ({t.turnuva_turu}) — Durum: <b>{t.durum}</b><br>"
                               f"Oynanan tur: {len(turlar)} / {t.toplam_tur} · Skoru beklenen maç: {bek} · "
                               f"Oyuncu sayısı: {len(sira)}")
