"""Ekran 1 – Oyuncu Yönetim Paneli."""
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QSpinBox, QVBoxLayout, QWidget)

from database.database_manager import VeritabaniHatasi
from models.oyuncu import Oyuncu
from ui.ortak import (bilgi, bos_etiket, buton, guvenli, hata, kart, onay, sayfa_basligi, secili_id, tablo,
                      tablo_doldur)


class OyuncuDialog(QDialog):
    def __init__(self, parent, oyuncu: Oyuncu | None = None):
        super().__init__(parent)
        self.setWindowTitle("Oyuncu Düzenle" if oyuncu else "Yeni Oyuncu Ekle")
        self.setMinimumWidth(400)
        self.oyuncu = oyuncu
        f = QFormLayout(self)
        f.setSpacing(12)
        self.ad = QLineEdit(oyuncu.ad_soyad if oyuncu else "")
        self.ad.setPlaceholderText("Örn: Kerem Kara")
        self.no = QLineEdit(oyuncu.kulup_no if oyuncu else "")
        self.no.setPlaceholderText("Örn: K-1042")
        self.elo = QSpinBox()
        self.elo.setRange(0, 3500)
        self.elo.setValue(oyuncu.elo_puan if oyuncu else 1200)
        self.durum = QComboBox()
        self.durum.addItems(["Aktif", "Pasif"])
        if oyuncu:
            self.durum.setCurrentText(oyuncu.katilim_durumu)
        f.addRow("Ad Soyad *", self.ad)
        f.addRow("Kulüp Numarası *", self.no)
        f.addRow("ELO Puanı", self.elo)
        f.addRow("Katılım Durumu", self.durum)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Save).setText("Kaydet")
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText("İptal")
        bb.accepted.connect(self.kaydet)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def kaydet(self):
        o = self.oyuncu or Oyuncu("", "")
        try:
            o.ad_soyad, o.kulup_no = self.ad.text().strip(), self.no.text().strip()
            o.elo_puan, o.katilim_durumu = self.elo.value(), self.durum.currentText()
            o.dogrula()
        except ValueError as e:
            hata(self, e, "Geçersiz Giriş")
            return
        self.sonuc = o
        self.accept()


class OyuncuSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(16)
        lay.addWidget(sayfa_basligi("Oyuncu Yönetimi", "Oyuncu ekleyin, güncelleyin, silin veya pasife alın. "
                                    "Arama ve filtreler anlık çalışır."))
        f, k = kart()
        sat = QHBoxLayout()
        self.ara = QLineEdit()
        self.ara.setPlaceholderText("🔍  İsim veya soyisim ile ara...")
        self.ara.textChanged.connect(self.yenile)
        self.durum = QComboBox()
        self.durum.addItems(["Tümü", "Aktif", "Pasif"])
        self.durum.currentIndexChanged.connect(self.yenile)
        self.emin, self.emax = QSpinBox(), QSpinBox()
        for s, v in ((self.emin, 0), (self.emax, 3500)):
            s.setRange(0, 3500)
            s.setValue(v)
            s.setSingleStep(50)
            s.valueChanged.connect(self.yenile)
        sat.addWidget(self.ara, 3)
        sat.addWidget(QLabel("Durum:"))
        sat.addWidget(self.durum)
        sat.addWidget(QLabel("ELO:"))
        sat.addWidget(self.emin)
        sat.addWidget(QLabel("–"))
        sat.addWidget(self.emax)
        k.addLayout(sat)
        bt = QHBoxLayout()
        bt.addWidget(buton("＋ Yeni Oyuncu Ekle", "yesil", self.ekle))
        bt.addWidget(buton("✏️ Düzenle", None, self.duzenle))
        bt.addWidget(buton("⏸ Pasife Al / Aktif Et", "turuncu", self.durum_degistir))
        bt.addWidget(buton("🗑 Sil", "kirmizi", self.sil))
        bt.addStretch()
        self.sayac = QLabel()
        self.sayac.setObjectName("altBaslik")
        bt.addWidget(self.sayac)
        k.addLayout(bt)
        self.t = tablo(["ID", "Ad Soyad", "Kulüp No", "ELO Puanı", "Katılım Durumu", "Kayıt Tarihi"])
        self.t.doubleClicked.connect(lambda _: self.duzenle())
        k.addWidget(self.t)
        self.bos = bos_etiket("Kayıtlı oyuncu bulunamadı. '＋ Yeni Oyuncu Ekle' ile başlayın.")
        k.addWidget(self.bos)
        lay.addWidget(f, 1)

    def yenile(self, *_):
        emin, emax = self.emin.value(), self.emax.value()
        if emin > emax:
            emin, emax = emax, emin
        r = self.app.db.oyunculari_getir(self.ara.text(), self.durum.currentText(), emin, emax)
        tablo_doldur(self.t, [(o["player_id"], o["ad_soyad"], o["kulup_no"], o["elo_puan"],
                               ("🟢 " if o["katilim_durumu"] == "Aktif" else "⚪ ") + o["katilim_durumu"],
                               o["kayit_tarihi"]) for o in r], 2)
        self.t.setVisible(bool(r))
        self.bos.setVisible(not r)
        self.sayac.setText(f"{len(r)} oyuncu listeleniyor")

    def _secili(self):
        pid = secili_id(self.t)
        if pid is None:
            raise VeritabaniHatasi("Lütfen önce tablodan bir oyuncu seçin.")
        return Oyuncu.satirdan(self.app.db.oyuncu_getir(pid))

    @guvenli
    def ekle(self):
        d = OyuncuDialog(self)
        if d.exec():
            self.app.db.oyuncu_ekle(d.sonuc)
            self.yenile()
            bilgi(self, f"{d.sonuc.ad_soyad} başarıyla eklendi.")

    @guvenli
    def duzenle(self):
        o = self._secili()
        d = OyuncuDialog(self, o)
        if d.exec():
            self.app.db.oyuncu_guncelle(d.sonuc)
            self.yenile()
            bilgi(self, "Oyuncu bilgileri güncellendi.")

    @guvenli
    def durum_degistir(self):
        o = self._secili()
        o.katilim_durumu = "Pasif" if o.katilim_durumu == "Aktif" else "Aktif"
        self.app.db.oyuncu_guncelle(o)
        self.yenile()
        bilgi(self, f"{o.ad_soyad} artık {o.katilim_durumu}.")

    @guvenli
    def sil(self):
        o = self._secili()
        db = self.app.db
        if db.oyuncu_gecmisi_var(o.player_id):
            if onay(self, f"{o.ad_soyad} adlı oyuncunun turnuva/maç geçmişi var ve veri bütünlüğü için "
                          "silinemez.\n\nBunun yerine oyuncu pasife alınsın mı?"):
                db.oyuncu_pasife_al(o.player_id)
                self.yenile()
            return
        if onay(self, f"{o.ad_soyad} kalıcı olarak silinsin mi?"):
            db.oyuncu_sil(o.player_id)
            self.yenile()
            bilgi(self, "Oyuncu silindi.")
