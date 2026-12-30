"""Ana pencere: sabit sidebar + sayfa yığını."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget,
                             QVBoxLayout, QWidget)

from managers.rapor_yonetici import RaporYoneticisi
from managers.turnuva_yonetici import TurnuvaYoneticisi
from ui.ayarlar_page import AyarlarSayfasi
from ui.dashboard import DashboardSayfasi
from ui.eslesme_page import EslesmeSayfasi
from ui.istatistik_page import IstatistikSayfasi
from ui.ortak import QSS
from ui.oyuncu_page import OyuncuSayfasi
from ui.rapor_page import RaporSayfasi
from ui.siralama_page import SiralamaSayfasi
from ui.skor_page import SkorSayfasi
from ui.turnuva_page import TurnuvaSayfasi

MENU = [("🏠", "Ana Sayfa"), ("👥", "Oyuncu Yönetimi"), ("🏆", "Turnuva Yönetimi"), ("🔀", "Tur ve Eşleştirme"),
        ("📝", "Skor Girişi"), ("📊", "Sıralama Tablosu"), ("📈", "İstatistikler ve Grafikler"),
        ("📄", "Raporlama"), ("⚙️", "Ayarlar")]


class AnaPencere(QMainWindow):
    def __init__(self, db, exports_dir):
        super().__init__()
        self.db = db
        self.exports_dir = exports_dir
        self.ty = TurnuvaYoneticisi(db)
        self.rapor = RaporYoneticisi(db, self.ty)
        self.setWindowTitle("Kulüp Turnuva Eşleştirme Sistemi")
        self.setMinimumSize(1100, 700)
        self.resize(1450, 900)
        self.setStyleSheet(QSS)

        merkez = QWidget()
        ana = QHBoxLayout(merkez)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(250)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 22, 14, 18)
        sl.setSpacing(4)
        logo = QLabel("♟  Kulüp Turnuva")
        logo.setStyleSheet("font-size:19px;font-weight:700;color:white;")
        alt = QLabel("Eşleştirme Sistemi")
        alt.setObjectName("logoAlt")
        sl.addWidget(logo)
        sl.addWidget(alt)
        sl.addSpacing(22)

        self.yigin = QStackedWidget()
        self.yigin.setObjectName("icerik")
        self.sayfalar = [DashboardSayfasi(self), OyuncuSayfasi(self), TurnuvaSayfasi(self), EslesmeSayfasi(self),
                         SkorSayfasi(self), SiralamaSayfasi(self), IstatistikSayfasi(self), RaporSayfasi(self),
                         AyarlarSayfasi(self)]
        self.grup = QButtonGroup(self)
        self.grup.setExclusive(True)
        for i, ((ikon, ad), s) in enumerate(zip(MENU, self.sayfalar)):
            b = QPushButton(f"{ikon}   {ad}")
            b.setObjectName("menuBtn")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self.grup.addButton(b, i)
            sl.addWidget(b)
            self.yigin.addWidget(s)
        self.grup.idClicked.connect(self.git)
        sl.addStretch()
        imza = QLabel("Kerem Kara · 202413211042\nGörsel Programlama 2026–2027")
        imza.setObjectName("logoAlt")
        sl.addWidget(imza)

        ana.addWidget(side)
        ana.addWidget(self.yigin, 1)
        self.setCentralWidget(merkez)
        self.git(0)

    def git(self, i, **kw):
        self.grup.button(i).setChecked(True)
        self.yigin.setCurrentIndex(i)
        self.sayfalar[i].yenile(**kw)

    def aktif_turnuva(self):
        v = self.db.ayar_getir("aktif_turnuva")
        if v and self.db.deger("SELECT 1 FROM Tournament WHERE tournament_id=?", (int(v),)):
            return int(v)
        return self.db.deger("SELECT tournament_id FROM Tournament WHERE arsiv=0 ORDER BY "
                             "(durum='Devam Ediyor') DESC, tournament_id DESC LIMIT 1")

    def aktif_yap(self, tid):
        if tid:
            self.db.ayar_kaydet("aktif_turnuva", tid)
