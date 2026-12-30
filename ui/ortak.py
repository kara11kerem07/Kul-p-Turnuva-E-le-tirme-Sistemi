"""Arayüz ortak stil ve yardımcı bileşenleri."""
import logging

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget, QAbstractItemView)

log = logging.getLogger(__name__)

RENK = dict(arka="#F4F6FA", sidebar="#172B4D", mavi="#2563EB", yesil="#16A34A", turuncu="#F59E0B",
            kirmizi="#DC2626", kart="#FFFFFF", metin="#1E293B", gri="#64748B")

QSS = f"""
* {{ font-family: 'Segoe UI', 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 13px; color: {RENK['metin']}; }}
QMainWindow, #icerik {{ background: {RENK['arka']}; }}
#sidebar {{ background: {RENK['sidebar']}; }}
#sidebar QLabel {{ color: white; }}
#logoAlt {{ color: #93C5FD; font-size: 11px; }}
#menuBtn {{ color: #CBD5E1; background: transparent; border: none; text-align: left; padding: 11px 18px;
           border-radius: 8px; font-size: 13.5px; }}
#menuBtn:hover {{ background: #22406E; color: white; }}
#menuBtn:checked {{ background: {RENK['mavi']}; color: white; font-weight: 600; }}
#kart {{ background: white; border-radius: 14px; border: 1px solid #E2E8F0; }}
#baslik {{ font-size: 22px; font-weight: 700; }}
#altBaslik {{ color: {RENK['gri']}; font-size: 12.5px; }}
#kartBaslik {{ font-size: 14.5px; font-weight: 600; }}
#statDeger {{ font-size: 26px; font-weight: 700; }}
#statEtiket {{ color: {RENK['gri']}; font-size: 12px; }}
#bos {{ color: {RENK['gri']}; font-style: italic; padding: 14px; }}
QPushButton {{ background: {RENK['mavi']}; color: white; border: none; border-radius: 8px; padding: 8px 16px;
              font-weight: 600; }}
QPushButton:hover {{ background: #1D4ED8; }}
QPushButton:disabled {{ background: #94A3B8; }}
QPushButton[tur="yesil"] {{ background: {RENK['yesil']}; }}
QPushButton[tur="yesil"]:hover {{ background: #15803D; }}
QPushButton[tur="kirmizi"] {{ background: {RENK['kirmizi']}; }}
QPushButton[tur="kirmizi"]:hover {{ background: #B91C1C; }}
QPushButton[tur="turuncu"] {{ background: {RENK['turuncu']}; }}
QPushButton[tur="ikincil"] {{ background: #E2E8F0; color: {RENK['metin']}; }}
QPushButton[tur="ikincil"]:hover {{ background: #CBD5E1; }}
QLineEdit, QSpinBox, QComboBox, QDateEdit, QTextEdit {{ background: white; border: 1px solid #CBD5E1;
              border-radius: 7px; padding: 6px 8px; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {{ border: 1px solid {RENK['mavi']}; }}
QTableWidget {{ background: white; border: none; gridline-color: #EEF2F7; alternate-background-color: #F8FAFC;
               selection-background-color: #DBEAFE; selection-color: {RENK['metin']}; }}
QHeaderView::section {{ background: #F1F5F9; border: none; border-bottom: 1px solid #E2E8F0; padding: 8px;
                       font-weight: 600; color: #334155; }}
QListWidget {{ background: white; border: 1px solid #E2E8F0; border-radius: 8px; }}
QScrollArea {{ border: none; background: transparent; }}
"""


def buton(metin, tur=None, tiklama=None):
    b = QPushButton(metin)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if tur:
        b.setProperty("tur", tur)
    if tiklama:
        b.clicked.connect(tiklama)
    return b


def kart(baslik=None):
    f = QFrame()
    f.setObjectName("kart")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(10)
    if baslik:
        l = QLabel(baslik)
        l.setObjectName("kartBaslik")
        lay.addWidget(l)
    return f, lay


def sayfa_basligi(baslik, aciklama):
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 4)
    lay.setSpacing(2)
    a = QLabel(baslik)
    a.setObjectName("baslik")
    b = QLabel(aciklama)
    b.setObjectName("altBaslik")
    b.setWordWrap(True)
    lay.addWidget(a)
    lay.addWidget(b)
    return w


def tablo(sutunlar):
    t = QTableWidget(0, len(sutunlar))
    t.setHorizontalHeaderLabels(sutunlar)
    t.verticalHeader().setVisible(False)
    t.setAlternatingRowColors(True)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.verticalHeader().setDefaultSectionSize(36)
    t.setShowGrid(False)
    return t


def tablo_doldur(t, satirlar, ortala_bas=1):
    t.setRowCount(0)
    for r, satir in enumerate(satirlar):
        t.insertRow(r)
        for c, v in enumerate(satir):
            it = QTableWidgetItem("" if v is None else str(v))
            if c >= ortala_bas:
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            t.setItem(r, c, it)


def secili_id(t, sutun=0):
    r = t.currentRow()
    if r < 0 or t.item(r, sutun) is None:
        return None
    try:
        return int(t.item(r, sutun).text())
    except ValueError:
        return None


def bilgi(parent, mesaj, baslik="Bilgi"):
    QMessageBox.information(parent, baslik, mesaj)


def hata(parent, mesaj, baslik="Hata"):
    QMessageBox.warning(parent, baslik, str(mesaj))


def onay(parent, mesaj, baslik="Onay"):
    return QMessageBox.question(parent, baslik, mesaj) == QMessageBox.StandardButton.Yes


def guvenli(fonk):
    """Buton işleyicilerinde beklenmeyen hataları loglayıp Türkçe mesaj gösterir (traceback gösterilmez)."""
    def sarici(self, *a, **k):
        try:
            return fonk(self)
        except (ValueError,) as e:
            hata(self, e, "Geçersiz Giriş")
        except Exception as e:  # VeritabaniHatasi, RaporHatasi vb.
            if type(e).__name__ in ("VeritabaniHatasi", "RaporHatasi"):
                hata(self, e)
            else:
                log.exception("Beklenmeyen hata")
                hata(self, "Beklenmeyen bir hata oluştu. Ayrıntılar log dosyasına kaydedildi.")
    return sarici


def bos_etiket(metin):
    l = QLabel(metin)
    l.setObjectName("bos")
    l.setAlignment(Qt.AlignmentFlag.AlignCenter)
    l.setWordWrap(True)
    return l


class TurnuvaSecici(QWidget):
    """Sayfaların üstünde kullanılan turnuva seçim kutusu."""
    def __init__(self, app, degisti):
        from PyQt6.QtWidgets import QComboBox
        super().__init__()
        self.app = app
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(QLabel("Turnuva:"))
        self.cb = QComboBox()
        self.cb.setMinimumWidth(320)
        lay.addWidget(self.cb)
        lay.addStretch()
        self.cb.currentIndexChanged.connect(lambda _: degisti())

    def yenile(self, arsiv_dahil=True):
        onceki = self.secili() or self.app.aktif_turnuva()
        self.cb.blockSignals(True)
        self.cb.clear()
        for t in self.app.ty.turnuvalari_getir(arsiv_dahil=arsiv_dahil):
            ek = " [Arşiv]" if t["arsiv"] else ""
            self.cb.addItem(f"{t['turnuva_adi']} — {t['durum']}{ek}", t["tournament_id"])
        i = self.cb.findData(onceki)
        self.cb.setCurrentIndex(i if i >= 0 else 0)
        self.cb.blockSignals(False)

    def secili(self):
        return self.cb.currentData()
