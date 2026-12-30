"""Ayarlar: yönetici adı, demo verisi, veritabanı bilgisi."""
import shutil
from datetime import datetime

from PyQt6.QtWidgets import QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ui.ortak import bilgi, buton, guvenli, kart, onay, sayfa_basligi


class AyarlarSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)
        lay.addWidget(sayfa_basligi("Ayarlar", "Uygulama tercihleri, demo verileri ve veritabanı işlemleri."))
        f, k = kart("Genel")
        form = QFormLayout()
        self.yonetici = QLineEdit()
        form.addRow("Yönetici adı:", self.yonetici)
        k.addLayout(form)
        k.addWidget(buton("💾 Kaydet", None, self.kaydet))
        lay.addWidget(f)
        f, k = kart("Demo Verileri")
        k.addWidget(QLabel("8 örnek oyuncu (kulüp no DEMO-01…08) ve 2 turu oynanmış bir İsviçre turnuvası ekler. "
                           "Mevcut kayıtlarınız silinmez veya değiştirilmez."))
        k.addWidget(buton("🧪 Demo Verisi Yükle", "yesil", self.demo))
        lay.addWidget(f)
        f, k = kart("Veritabanı")
        self.yol = QLabel()
        self.yol.setWordWrap(True)
        k.addWidget(self.yol)
        h = QHBoxLayout()
        h.addWidget(buton("🗂 Yedek Al", "ikincil", self.yedek))
        h.addStretch()
        k.addLayout(h)
        lay.addWidget(f)
        lay.addStretch()

    def yenile(self, **_):
        db = self.app.db
        self.yonetici.setText(db.ayar_getir("yonetici", "Kerem Kara"))
        self.yol.setText(f"Dosya: {db.db_yolu}<br>Oyuncu: {db.deger('SELECT COUNT(*) FROM Player')} · Turnuva: "
                         f"{db.deger('SELECT COUNT(*) FROM Tournament')} · Maç: {db.deger('SELECT COUNT(*) FROM Match')}")

    @guvenli
    def kaydet(self):
        ad = self.yonetici.text().strip()
        if not ad:
            raise ValueError("Yönetici adı boş olamaz.")
        self.app.db.ayar_kaydet("yonetici", ad)
        bilgi(self, "Ayarlar kaydedildi.")

    @guvenli
    def demo(self):
        if onay(self, "Demo oyuncuları ve örnek turnuva eklensin mi?"):
            tid = self.app.ty.demo_yukle()
            self.app.aktif_yap(tid)
            self.yenile()
            bilgi(self, "Demo verileri yüklendi. Tur ve Eşleştirme ekranından 3. turu oluşturabilirsiniz.")

    @guvenli
    def yedek(self):
        yol, _ = QFileDialog.getSaveFileName(self, "Yedek Kaydet", f"yedek_{datetime.now():%Y%m%d_%H%M}.db",
                                             "SQLite (*.db)")
        if yol:
            self.app.db.conn.commit()
            shutil.copy(self.app.db.db_yolu, yol)
            bilgi(self, f"Yedek alındı:\n{yol}")
