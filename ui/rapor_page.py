"""Raporlama ve Dışa Aktarma (CSV / PDF)."""
from datetime import datetime

from PyQt6.QtWidgets import QFileDialog, QGridLayout, QLabel, QVBoxLayout, QWidget

from database.database_manager import VeritabaniHatasi
from ui.ortak import TurnuvaSecici, bilgi, buton, guvenli, hata, kart, sayfa_basligi


class RaporSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)
        lay.addWidget(sayfa_basligi("Raporlama", "Verileri CSV (Excel uyumlu, Türkçe karakterli) veya turnuva "
                                    "raporunu PDF olarak dışa aktarın. Kaydedilecek konumu siz seçersiniz."))
        self.secici = TurnuvaSecici(app, lambda: None)
        lay.addWidget(self.secici)
        g = QGridLayout()
        g.setSpacing(14)
        ogeler = [("👥 Oyuncu Listesi", "Tüm oyuncular (CSV)", "oyuncular", False),
                  ("🏆 Turnuva Listesi", "Tüm turnuvalar (CSV)", "turnuvalar", False),
                  ("🎯 Maç Sonuçları", "Seçili turnuvanın maçları (CSV)", "maclar", True),
                  ("📊 Güncel Sıralama", "Seçili turnuvanın sıralaması (CSV)", "siralama", True),
                  ("📈 Oyuncu İstatistikleri", "Galibiyet oranı, puan/maç (CSV)", "istatistik", True)]
        for i, (ad, acik, anahtar, turnuvali) in enumerate(ogeler):
            f, k = kart(ad)
            k.addWidget(QLabel(acik))
            k.addWidget(buton("⬇ CSV Kaydet", None, lambda _=False, a=anahtar, t=turnuvali: self.csv(a, t)))
            g.addWidget(f, i // 3, i % 3)
        f, k = kart("📄 PDF Turnuva Raporu")
        k.addWidget(QLabel("Turnuva bilgileri, sıralama ve oyuncu istatistikleri"))
        k.addWidget(buton("⬇ PDF Oluştur", "kirmizi", self.pdf))
        g.addWidget(f, 1, 2)
        lay.addLayout(g)
        lay.addStretch()

    def yenile(self, **_):
        self.secici.yenile()

    def _tid(self):
        tid = self.secici.secili()
        if not tid:
            raise VeritabaniHatasi("Önce bir turnuva oluşturun/seçin.")
        return tid

    @guvenli
    def csv(self, anahtar, turnuvali):
        r = self.app.rapor
        df = getattr(r, f"{anahtar}_df")(self._tid()) if turnuvali else getattr(r, f"{anahtar}_df")()
        if df.empty:
            hata(self, "Dışa aktarılacak kayıt bulunamadı.", "Boş Veri")
            return
        yol, _ = QFileDialog.getSaveFileName(self, "CSV Kaydet", str(
            self.app.exports_dir / f"{anahtar}_{datetime.now():%Y%m%d_%H%M}.csv"), "CSV (*.csv)")
        if yol:
            r.csv_kaydet(df, yol)
            bilgi(self, f"{len(df)} satır kaydedildi:\n{yol}")

    @guvenli
    def pdf(self):
        tid = self._tid()
        yol, _ = QFileDialog.getSaveFileName(self, "PDF Kaydet", str(
            self.app.exports_dir / f"turnuva_raporu_{datetime.now():%Y%m%d_%H%M}.pdf"), "PDF (*.pdf)")
        if yol:
            self.app.rapor.pdf_olustur(tid, yol)
            bilgi(self, f"PDF raporu oluşturuldu:\n{yol}")
