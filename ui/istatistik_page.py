"""İstatistikler ve Grafikler (Matplotlib, PyQt6'ya gömülü)."""
import matplotlib

matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from ui.ortak import TurnuvaSecici, bos_etiket, kart, sayfa_basligi

matplotlib.rcParams["font.family"] = "DejaVu Sans"  # Türkçe karakterleri destekler
MAVI, YESIL, KIRMIZI, GRI, TURUNCU = "#2563EB", "#16A34A", "#DC2626", "#94A3B8", "#F59E0B"


def grafik_ciz(fig, sira, tur_skor):
    """Altı grafiği verilen figüre çizer. Arayüzden bağımsızdır (testlerde de kullanılır)."""
    fig.clear()
    ad = [s["ad_soyad"].split()[0] + " " + s["ad_soyad"].split()[-1][:1] + "." for s in sira]
    ax = fig.subplots(2, 3)
    a = ax[0][0]
    a.barh(ad[::-1], [s["toplam_puan"] for s in sira][::-1], color=MAVI)
    a.set_title("Oyuncuların Toplam Puanı")
    a.set_xlabel("Puan")
    a = ax[0][1]
    a.bar(ad, [s["galibiyet"] for s in sira], color=YESIL)
    a.set_title("Galibiyet Sayıları")
    a.set_ylabel("Galibiyet")
    a.tick_params(axis="x", rotation=45, labelsize=7)
    a = ax[0][2]
    g, b, m = (sum(s[k] for s in sira) for k in ("galibiyet", "beraberlik", "maglubiyet"))
    if g + b + m:
        a.pie([g, b, m], labels=["Galibiyet", "Beraberlik", "Mağlubiyet"], colors=[YESIL, GRI, KIRMIZI],
              autopct="%1.0f%%", startangle=90)
    a.set_title("Galibiyet / Beraberlik / Mağlubiyet")
    a = ax[1][0]
    turlar = sorted(tur_skor)
    if turlar:
        a.boxplot([tur_skor[t] for t in turlar], tick_labels=[f"{t}. Tur" for t in turlar])
    a.set_title("Tur Bazlı Skor Dağılımı")
    a.set_ylabel("Maç başına skor")
    a = ax[1][1]
    top = sira[:5]
    a.bar([ad[i] for i in range(len(top))], [s["toplam_puan"] for s in top],
          color=["#CA8A04", "#94A3B8", "#C2410C", MAVI, MAVI][:len(top)])
    a.set_title("En Başarılı 5 Oyuncu")
    a.set_ylabel("Puan")
    a.tick_params(axis="x", rotation=30, labelsize=7)
    a = ax[1][2]
    oran = [s["galibiyet"] / s["oynanan_mac"] * 100 if s["oynanan_mac"] else 0 for s in sira]
    a.scatter([s["averaj"] for s in sira], oran, s=[40 + s["toplam_puan"] * 40 for s in sira], color=TURUNCU,
              alpha=.8, edgecolor="#172B4D")
    for x, y, n in zip([s["averaj"] for s in sira], oran, ad):
        a.annotate(n, (x, y), fontsize=7, xytext=(3, 3), textcoords="offset points")
    a.set_title("Performans Karşılaştırması")
    a.set_xlabel("Averaj")
    a.set_ylabel("Galibiyet oranı (%)")
    for satir in ax:
        for a in satir:
            a.title.set_fontsize(10)
            for sp in ("top", "right"):
                a.spines[sp].set_visible(False)
    fig.tight_layout(pad=1.6)


class IstatistikSayfasi(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)
        lay.addWidget(sayfa_basligi("İstatistikler ve Grafikler", "Grafikler seçili turnuvanın veritabanındaki "
                                    "gerçek maç sonuçlarından üretilir."))
        self.secici = TurnuvaSecici(app, self.yenile)
        lay.addWidget(self.secici)
        f, self.k = kart()
        self.fig = Figure(figsize=(12, 7), facecolor="white")
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.k.addWidget(self.canvas)
        self.bos = bos_etiket("Bu turnuvada henüz skoru girilmiş maç yok. Grafikler ilk skorlardan sonra oluşur.")
        self.k.addWidget(self.bos)
        lay.addWidget(f, 1)

    def yenile(self, **_):
        self.secici.yenile()
        tid = self.secici.secili()
        sira = self.app.ty.siralama.siralama_getir(tid) if tid else []
        oynandi = any(s["oynanan_mac"] for s in sira)
        self.canvas.setVisible(oynandi)
        self.bos.setVisible(not oynandi)
        if not oynandi:
            return
        tur_skor = {}
        for m in self.app.ty.maclari_getir(tid):
            if m["durum"] == "Tamamlandı" and not m["bye_durumu"]:
                tur_skor.setdefault(m["tur_no"], []).extend([m["skor1"], m["skor2"]])
        grafik_ciz(self.fig, sira, tur_skor)
        self.canvas.draw()
