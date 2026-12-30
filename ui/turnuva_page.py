"""Turnuva Yönetimi."""
from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
                             QLineEdit, QListWidget, QListWidgetItem, QSpinBox, QTextEdit, QVBoxLayout, QWidget)
from PyQt6.QtCore import Qt

from database.database_manager import VeritabaniHatasi
from models.turnuva import TURNUVA_TURLERI, Turnuva
from ui.ortak import bilgi, bos_etiket, buton, guvenli, hata, kart, onay, sayfa_basligi, secili_id, tablo, tablo_doldur


class TurnuvaDialog(QDialog):
    def __init__(self, parent, app, turnuva: Turnuva | None = None):
        super().__init__(parent)
        self.app, self.turnuva = app, turnuva
        self.setWindowTitle("Turnuva Düzenle" if turnuva else "Yeni Turnuva Oluştur")
        self.setMinimumSize(520, 600)
        f = QFormLayout(self)
        self.ad = QLineEdit(turnuva.turnuva_adi if turnuva else "")
        self.acik = QTextEdit(turnuva.aciklama if turnuva else "")
        self.acik.setMaximumHeight(70)
        self.tur = QComboBox()
        self.tur.addItems(TURNUVA_TURLERI)
        self.tarih = QDateEdit(QDate.currentDate())
        self.tarih.setCalendarPopup(True)
        self.tarih.setDisplayFormat("dd.MM.yyyy")
        self.sayi = QSpinBox()
        self.sayi.setRange(1, 50)
        self.sayi.setValue(5)
        if turnuva:
            self.tur.setCurrentText(turnuva.turnuva_turu)
            self.tarih.setDate(QDate.fromString(turnuva.baslangic_tarihi[:10], "yyyy-MM-dd"))
            self.sayi.setValue(turnuva.toplam_tur)
        self.liste = QListWidget()
        secili = {o["player_id"] for o in app.ty.turnuva_oyunculari(turnuva.tournament_id)} if turnuva else set()
        for o in app.db.oyunculari_getir(durum="Aktif"):
            it = QListWidgetItem(f"{o['ad_soyad']}  (ELO {o['elo_puan']})")
            it.setData(Qt.ItemDataRole.UserRole, o["player_id"])
            it.setCheckState(Qt.CheckState.Checked if (o["player_id"] in secili or not turnuva)
                             else Qt.CheckState.Unchecked)
            self.liste.addItem(it)
        self.oyuncu_kilit = bool(turnuva and turnuva.durum != "Hazırlanıyor")
        self.liste.setEnabled(not self.oyuncu_kilit)
        hepsi = QCheckBox("Tümünü seç")
        hepsi.setChecked(not turnuva)
        hepsi.toggled.connect(lambda v: [self.liste.item(i).setCheckState(
            Qt.CheckState.Checked if v else Qt.CheckState.Unchecked) for i in range(self.liste.count())])
        hepsi.setEnabled(not self.oyuncu_kilit)
        f.addRow("Turnuva Adı *", self.ad)
        f.addRow("Açıklama", self.acik)
        f.addRow("Turnuva Türü", self.tur)
        f.addRow("Başlangıç Tarihi", self.tarih)
        f.addRow("Planlanan Tur Sayısı", self.sayi)
        f.addRow("Katılacak Oyuncular", hepsi)
        f.addRow(self.liste)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Save).setText("Kaydet")
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText("İptal")
        bb.accepted.connect(self.kaydet)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def kaydet(self):
        t = self.turnuva or Turnuva("")
        t.turnuva_adi, t.aciklama = self.ad.text().strip(), self.acik.toPlainText().strip()
        t.turnuva_turu, t.toplam_tur = self.tur.currentText(), self.sayi.value()
        t.baslangic_tarihi = self.tarih.date().toString("yyyy-MM-dd")
        self.idler = [self.liste.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.liste.count())
                      if self.liste.item(i).checkState() == Qt.CheckState.Checked]
        try:
            t.dogrula()
            if not self.idler and not self.oyuncu_kilit:
                raise ValueError("Turnuvaya katılacak en az bir oyuncu seçmelisiniz.")
        except ValueError as e:
            hata(self, e, "Geçersiz Giriş")
            return
        self.sonuc = t
        self.accept()


class TurnuvaSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(16)
        lay.addWidget(sayfa_basligi("Turnuva Yönetimi", "Turnuva oluşturun, oyuncuları seçin, başlatın, tamamlayın "
                                    "ve arşivleyin. Her turnuvanın oyuncu, tur ve maçları birbirinden bağımsızdır."))
        f, k = kart()
        bt = QHBoxLayout()
        bt.addWidget(buton("＋ Yeni Turnuva", "yesil", self.ekle))
        bt.addWidget(buton("✏️ Düzenle", None, self.duzenle))
        bt.addWidget(buton("▶ Başlat", None, self.baslat))
        bt.addWidget(buton("✔ Tamamla", "turuncu", self.tamamla))
        bt.addWidget(buton("🗄 Arşivle / Geri Al", "ikincil", self.arsivle))
        bt.addWidget(buton("⭐ Aktif Yap", "ikincil", self.aktif))
        bt.addWidget(buton("🗑 Sil", "kirmizi", self.sil))
        bt.addStretch()
        self.arsiv = QCheckBox("Arşivdekileri göster")
        self.arsiv.toggled.connect(self.yenile)
        bt.addWidget(self.arsiv)
        k.addLayout(bt)
        self.t = tablo(["ID", "Turnuva Adı", "Tür", "Başlangıç", "Tur (Oynanan/Plan)", "Oyuncu", "Durum", "Aktif"])
        self.t.doubleClicked.connect(lambda _: self.duzenle())
        k.addWidget(self.t)
        self.bos = bos_etiket("Henüz turnuva yok. '＋ Yeni Turnuva' ile oluşturun.")
        k.addWidget(self.bos)
        lay.addWidget(f, 1)

    def yenile(self, *_):
        aktif = self.app.aktif_turnuva()
        r = self.app.ty.turnuvalari_getir(self.arsiv.isChecked())
        tablo_doldur(self.t, [(t["tournament_id"], t["turnuva_adi"] + (" [Arşiv]" if t["arsiv"] else ""),
                               t["turnuva_turu"], t["baslangic_tarihi"], f"{t['tur_sayisi']} / {t['toplam_tur']}",
                               t["oyuncu_sayisi"], t["durum"], "⭐" if t["tournament_id"] == aktif else "")
                              for t in r], 2)
        self.t.setVisible(bool(r))
        self.bos.setVisible(not r)

    def _tid(self):
        tid = secili_id(self.t)
        if tid is None:
            raise VeritabaniHatasi("Lütfen önce tablodan bir turnuva seçin.")
        return tid

    @guvenli
    def ekle(self):
        if not self.app.db.oyunculari_getir(durum="Aktif"):
            raise VeritabaniHatasi("Turnuvaya katılacak aktif oyuncu yok. Önce oyuncu ekleyin.")
        d = TurnuvaDialog(self, self.app)
        if d.exec():
            tid = self.app.ty.turnuva_olustur(d.sonuc, d.idler)
            self.app.aktif_yap(tid)
            self.yenile()
            bilgi(self, "Turnuva oluşturuldu. Başlatmak için '▶ Başlat' butonunu kullanın.")

    @guvenli
    def duzenle(self):
        t = self.app.ty.turnuva_getir(self._tid())
        d = TurnuvaDialog(self, self.app, t)
        if d.exec():
            self.app.ty.turnuva_guncelle(d.sonuc, None if d.oyuncu_kilit else d.idler)
            self.yenile()
            bilgi(self, "Turnuva güncellendi.")

    @guvenli
    def baslat(self):
        tid = self._tid()
        self.app.ty.turnuva_baslat(tid)
        self.yenile()
        if onay(self, "Turnuva başlatıldı. Şimdi 1. tur eşleştirme ekranına gidilsin mi?"):
            self.app.git(3)

    @guvenli
    def tamamla(self):
        tid = self._tid()
        if onay(self, "Turnuva tamamlansın mı? Tamamlanan turnuvaya yeni tur ve skor girilemez."):
            self.app.ty.turnuva_tamamla(tid)
            self.yenile()
            bilgi(self, "Turnuva tamamlandı. Final sıralamasını Sıralama ve Raporlama sayfalarında görebilirsiniz.")

    @guvenli
    def arsivle(self):
        tid = self._tid()
        t = self.app.ty.turnuva_getir(tid)
        self.app.ty.turnuva_arsivle(tid, not t.arsiv)
        self.yenile()

    @guvenli
    def aktif(self):
        self.app.aktif_yap(self._tid())
        self.yenile()

    @guvenli
    def sil(self):
        tid = self._tid()
        if onay(self, "Seçili turnuva silinsin mi?"):
            self.app.ty.turnuva_sil(tid)
            self.yenile()
