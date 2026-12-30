"""Ekran 4 – Sıralama Tablosu."""
from datetime import datetime

from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QVBoxLayout, QWidget

from database.database_manager import VeritabaniHatasi
from ui.ortak import TurnuvaSecici, bilgi, bos_etiket, buton, guvenli, kart, sayfa_basligi, tablo, tablo_doldur

MADALYA = {1: ("🥇", "#FEF3C7"), 2: ("🥈", "#F1F5F9"), 3: ("🥉", "#FFEDD5")}


class SiralamaSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)
        lay.addWidget(sayfa_basligi("Sıralama Tablosu", "Sıralama önceliği: Toplam Puan › Averaj › Galibiyet › ELO. "
                                    "Her skor girişinden sonra otomatik güncellenir."))
        ust = QHBoxLayout()
        self.secici = TurnuvaSecici(app, self.yenile)
        ust.addWidget(self.secici, 1)
        ust.addWidget(buton("⬇ CSV Olarak Dışa Aktar", None, self.csv))
        lay.addLayout(ust)
        f, k = kart()
        self.t = tablo(["Sıra", "Oyuncu", "Oynanan Maç", "Galibiyet", "Beraberlik", "Mağlubiyet", "Toplam Puan",
                        "Averaj", "ELO"])
        k.addWidget(self.t)
        self.bos = bos_etiket("Gösterilecek sıralama yok. Bir turnuva oluşturup başlatın.")
        k.addWidget(self.bos)
        lay.addWidget(f, 1)

    def yenile(self, **_):
        self.secici.yenile()
        tid = self.secici.secili()
        r = self.app.ty.siralama.siralama_getir(tid) if tid else []
        tablo_doldur(self.t, [(f"{MADALYA.get(s['sira'], ('',))[0]} {s['sira']}", s["ad_soyad"], s["oynanan_mac"],
                               s["galibiyet"], s["beraberlik"], s["maglubiyet"], f"{s['toplam_puan']:g}",
                               f"{s['averaj']:+d}", s["elo_puan"]) for s in r], 2)
        for i in range(min(3, len(r))):
            for c in range(self.t.columnCount()):
                self.t.item(i, c).setBackground(QColor(MADALYA[i + 1][1]))
        self.t.setVisible(bool(r))
        self.bos.setVisible(not r)

    @guvenli
    def csv(self):
        tid = self.secici.secili()
        if not tid:
            raise VeritabaniHatasi("Önce bir turnuva seçin.")
        yol, _ = QFileDialog.getSaveFileName(self, "Sıralamayı Kaydet", str(
            self.app.exports_dir / f"siralama_{datetime.now():%Y%m%d_%H%M}.csv"), "CSV (*.csv)")
        if yol:
            self.app.rapor.csv_kaydet(self.app.rapor.siralama_df(tid), yol)
            bilgi(self, f"Sıralama kaydedildi:\n{yol}")
