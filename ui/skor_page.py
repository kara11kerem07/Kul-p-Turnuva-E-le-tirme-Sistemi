"""Ekran 3 – Skor Giriş & Maç Detay."""
from PyQt6.QtWidgets import QFormLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget
from PyQt6.QtGui import QIntValidator

from database.database_manager import VeritabaniHatasi
from ui.ortak import TurnuvaSecici, bilgi, bos_etiket, buton, guvenli, kart, onay, sayfa_basligi, secili_id, tablo, \
    tablo_doldur


class SkorSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.match_id = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)
        lay.addWidget(sayfa_basligi("Skor Girişi", "Listeden maç seçin, skorları girin ve onaylayın. Puanlar ve "
                                    "sıralama otomatik güncellenir (G: 1 · B: 0,5 · M: 0 · BYE: 1)."))
        self.secici = TurnuvaSecici(app, self.yenile)
        lay.addWidget(self.secici)
        govde = QHBoxLayout()
        govde.setSpacing(14)
        f, k = kart("Maçlar")
        self.t = tablo(["ID", "Tur", "Masa", "Oyuncu 1", "Skor", "Oyuncu 2", "Durum"])
        self.t.setColumnHidden(0, True)
        self.t.itemSelectionChanged.connect(self._sec)
        k.addWidget(self.t)
        self.bos = bos_etiket("Skor girilecek maç yok. Önce Tur ve Eşleştirme ekranından tur oluşturun.")
        k.addWidget(self.bos)
        govde.addWidget(f, 3)

        f2, k2 = kart("Maç Detayı")
        f2.setMinimumWidth(360)
        self.baslik = QLabel("Bir maç seçin")
        self.baslik.setStyleSheet("font-size:18px;font-weight:700;color:#2563EB;")
        k2.addWidget(self.baslik)
        form = QFormLayout()
        self.o1, self.o2 = QLabel("-"), QLabel("-")
        self.s1, self.s2 = QLineEdit(), QLineEdit()
        for s in (self.s1, self.s2):
            s.setValidator(QIntValidator(0, 999))
            s.setPlaceholderText("0")
        form.addRow("Oyuncu 1:", self.o1)
        form.addRow("Skor:", self.s1)
        form.addRow("Oyuncu 2:", self.o2)
        form.addRow("Skor:", self.s2)
        k2.addLayout(form)
        self.durum = QLabel()
        self.durum.setWordWrap(True)
        k2.addWidget(self.durum)
        self.kaydet_btn = buton("✔ Skoru Kaydet ve Onayla", "yesil", self.kaydet)
        k2.addWidget(self.kaydet_btn)
        k2.addStretch()
        govde.addWidget(f2, 2)
        lay.addLayout(govde, 1)

    def yenile(self, match_id=None, **_):
        if match_id:
            m = self.app.ty.mac_getir(match_id)
            if m:
                self.app.aktif_yap(m["tournament_id"])
        self.secici.yenile()
        tid = self.secici.secili()
        maclar = [m for m in self.app.ty.maclari_getir(tid) if not m["bye_durumu"]] if tid else []
        maclar.sort(key=lambda m: (m["durum"] != "Bekliyor", -m["tur_no"], m["masa_no"]))
        self.t.blockSignals(True)
        tablo_doldur(self.t, [(m["match_id"], m["tur_no"], m["masa_no"], m["ad1"],
                               "-" if m["skor1"] is None else f"{m['skor1']} - {m['skor2']}", m["ad2"],
                               ("⏳ " if m["durum"] == "Bekliyor" else "✅ ") + m["durum"]) for m in maclar])
        self.t.blockSignals(False)
        self.t.setVisible(bool(maclar))
        self.bos.setVisible(not maclar)
        hedef = match_id or self.match_id
        for r in range(self.t.rowCount()):
            if int(self.t.item(r, 0).text()) == hedef:
                self.t.selectRow(r)
                break
        else:
            self.match_id = None
            self._goster(None)

    def _sec(self):
        self.match_id = secili_id(self.t)
        self._goster(self.app.ty.mac_getir(self.match_id) if self.match_id else None)

    def _goster(self, m):
        aktif = bool(m)
        for w in (self.s1, self.s2, self.kaydet_btn):
            w.setEnabled(aktif)
        if not m:
            self.baslik.setText("Bir maç seçin")
            self.o1.setText("-"), self.o2.setText("-"), self.s1.clear(), self.s2.clear(), self.durum.clear()
            return
        self.baslik.setText(f"{m['tur_no']}. TUR – MASA {m['masa_no']}")
        self.o1.setText(f"<b>{m['ad1']}</b>")
        self.o2.setText(f"<b>{m['ad2']}</b>")
        self.s1.setText("" if m["skor1"] is None else str(m["skor1"]))
        self.s2.setText("" if m["skor2"] is None else str(m["skor2"]))
        if m["durum"] == "Tamamlandı":
            self.durum.setText("Bu maç tamamlandı. Skoru değiştirirseniz eski sonucun puan etkisi geri alınıp "
                               "yeni sonuç hesaplanır.")
            self.kaydet_btn.setText("✏️ Skoru Düzelt")
        else:
            self.durum.setText("Skor bekleniyor.")
            self.kaydet_btn.setText("✔ Skoru Kaydet ve Onayla")

    @guvenli
    def kaydet(self):
        if not self.match_id:
            raise VeritabaniHatasi("Lütfen önce bir maç seçin.")
        m = self.app.ty.mac_getir(self.match_id)
        duzeltme = m["durum"] == "Tamamlandı"
        if duzeltme and not onay(self, "Tamamlanmış maçın skoru değiştirilsin mi?"):
            return
        mac = self.app.ty.skor_kaydet(self.match_id, self.s1.text(), self.s2.text(), duzeltme)
        sonuc = "Beraberlik" if mac.kazanan_id is None else \
            f"Kazanan: {m['ad1'] if mac.kazanan_id == m['oyuncu1_id'] else m['ad2']}"
        self.yenile()
        bilgi(self, f"Skor kaydedildi ({mac.skor1} - {mac.skor2}). {sonuc}.\nSıralama güncellendi.")
