"""Ekran 2 – Tur ve Eşleştirme."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from database.database_manager import VeritabaniHatasi
from ui.ortak import RENK, TurnuvaSecici, bilgi, bos_etiket, buton, guvenli, kart, sayfa_basligi


class EslesmeSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)
        lay.addWidget(sayfa_basligi("Tur ve Eşleştirme", "İsviçre Sistemi: oyuncular puana göre sıralanır, yakın "
                                    "puanlılar eşleşir, daha önce karşılaşanlar tekrar eşleşmez, tek sayıda BYE verilir."))
        self.secici = TurnuvaSecici(app, self.yenile)
        lay.addWidget(self.secici)
        f, k = kart()
        ust = QHBoxLayout()
        self.bilgi = QLabel()
        self.bilgi.setWordWrap(True)
        ust.addWidget(self.bilgi, 1)
        ust.addWidget(QLabel("Görüntülenen tur:"))
        self.tur_cb = QComboBox()
        self.tur_cb.currentIndexChanged.connect(lambda _: self._kartlar())
        ust.addWidget(self.tur_cb)
        self.esle_btn = buton("🔀 Otomatik Eşleştir (Yeni Tur)", "yesil", self.eslestir)
        ust.addWidget(self.esle_btn)
        k.addLayout(ust)
        lay.addWidget(f)
        self.alan = QScrollArea()
        self.alan.setWidgetResizable(True)
        lay.addWidget(self.alan, 1)

    def yenile(self, **_):
        self.secici.yenile()
        tid = self.secici.secili()
        self.tur_cb.blockSignals(True)
        self.tur_cb.clear()
        if not tid:
            self.bilgi.setText("Henüz turnuva yok. Önce Turnuva Yönetimi'nden bir turnuva oluşturun.")
            self.esle_btn.setEnabled(False)
        else:
            self.app.aktif_yap(tid)
            t = self.app.ty.turnuva_getir(tid)
            turlar = self.app.ty.turlari_getir(tid)
            tamam = sum(1 for r in turlar if r["durum"] == "Tamamlandı")
            mevcut = turlar[-1]["tur_no"] if turlar else 0
            self.bilgi.setText(f"<b style='font-size:16px'>{t.turnuva_adi}</b><br>Tür: {t.turnuva_turu} · Durum: "
                               f"<b>{t.durum}</b> · Mevcut tur: <b>{mevcut}</b> · Tamamlanan tur: {tamam} · "
                               f"Toplam tur: {t.toplam_tur}")
            self.esle_btn.setEnabled(t.durum == "Devam Ediyor")
            for r in turlar:
                self.tur_cb.addItem(f"{r['tur_no']}. Tur ({r['durum']})", r["round_id"])
            self.tur_cb.setCurrentIndex(self.tur_cb.count() - 1)
        self.tur_cb.blockSignals(False)
        self._kartlar()

    def _kartlar(self):
        ic = QWidget()
        g = QGridLayout(ic)
        g.setSpacing(14)
        g.setAlignment(Qt.AlignmentFlag.AlignTop)
        tid, rid = self.secici.secili(), self.tur_cb.currentData()
        maclar = self.app.ty.maclari_getir(tid, rid) if tid and rid else []
        if not maclar:
            g.addWidget(bos_etiket("Bu turnuvada henüz eşleştirme yapılmadı. Turnuva başlatıldıysa "
                                   "'Otomatik Eşleştir' butonuna basın."), 0, 0)
        for i, m in enumerate(maclar):
            g.addWidget(self._mac_karti(m), i // 2, i % 2)
        self.alan.setWidget(ic)

    def _mac_karti(self, m):
        f, l = kart()
        tamam = m["durum"] == "Tamamlandı"
        renk = RENK["yesil"] if tamam else RENK["turuncu"]
        f.setStyleSheet(f"#kart {{ border-left: 5px solid {renk}; }}")
        ust = QHBoxLayout()
        ust.addWidget(QLabel(f"<b style='color:{RENK['mavi']}'>MASA {m['masa_no']}</b>"))
        ust.addStretch()
        d = QLabel("BYE (+1 puan)" if m["bye_durumu"] else m["durum"])
        d.setStyleSheet(f"color:{renk};font-weight:600;")
        ust.addWidget(d)
        l.addLayout(ust)
        o2 = "<i>BYE</i>" if m["bye_durumu"] else f"{m['ad2']} <span style='color:#64748B'>({m['puan2']:g} Puan)</span>"
        skor = f"<b style='font-size:18px'>{m['skor1']} - {m['skor2']}</b>" if tamam and not m["bye_durumu"] \
            else "<b style='color:#94A3B8'>VS</b>"
        satir = QLabel(f"<span style='font-size:14px'>{m['ad1']} <span style='color:#64748B'>({m['puan1']:g} Puan)"
                       f"</span> &nbsp; {skor} &nbsp; {o2}</span>")
        satir.setWordWrap(True)
        l.addWidget(satir)
        if not m["bye_durumu"]:
            bt = QHBoxLayout()
            bt.addStretch()
            bt.addWidget(buton("Detay", "ikincil", lambda _=False, i=m["match_id"]: self.app.git(4, match_id=i)))
            bt.addWidget(buton("Skoru Düzelt" if tamam else "Skor Gir", "turuncu" if tamam else None,
                               lambda _=False, i=m["match_id"]: self.app.git(4, match_id=i)))
            l.addLayout(bt)
        return f

    @guvenli
    def eslestir(self):
        tid = self.secici.secili()
        if not tid:
            raise VeritabaniHatasi("Önce bir turnuva seçin.")
        _rid, uyarilar = self.app.ty.yeni_tur_olustur(tid)
        self.yenile()
        mesaj = "Yeni tur eşleştirildi ve maçlar kaydedildi."
        if uyarilar:
            mesaj += "\n\n⚠ Uyarı:\n" + "\n".join(uyarilar)
        bilgi(self, mesaj)
