"""Oyuncu modeli."""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Oyuncu:
    """Oyuncunun kişisel bilgilerini ve turnuva istatistiklerini temsil eder."""
    ad_soyad: str
    kulup_no: str
    elo_puan: int = 1200
    katilim_durumu: str = "Aktif"
    player_id: int | None = None
    kayit_tarihi: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    # istatistikler (turnuva bazlı, veritabanında Standings tablosunda tutulur)
    toplam_puan: float = 0.0
    galibiyet: int = 0
    beraberlik: int = 0
    maglubiyet: int = 0
    averaj: int = 0
    oynanan_mac: int = 0

    def dogrula(self):
        if not str(self.ad_soyad or "").strip():
            raise ValueError("Oyuncu adı soyadı boş bırakılamaz.")
        if len(self.ad_soyad.strip()) < 3:
            raise ValueError("Oyuncu adı soyadı en az 3 karakter olmalıdır.")
        if not str(self.kulup_no or "").strip():
            raise ValueError("Kulüp numarası boş bırakılamaz.")
        try:
            elo = int(self.elo_puan)
        except (TypeError, ValueError):
            raise ValueError("ELO puanı tam sayı olmalıdır.")
        if not 0 <= elo <= 3500:
            raise ValueError("ELO puanı 0 ile 3500 arasında olmalıdır.")
        if self.katilim_durumu not in ("Aktif", "Pasif"):
            raise ValueError("Katılım durumu 'Aktif' veya 'Pasif' olmalıdır.")
        return True

    def guncelle(self, **alanlar):
        for k, v in alanlar.items():
            if not hasattr(self, k):
                raise AttributeError(f"Bilinmeyen alan: {k}")
            setattr(self, k, v)
        self.dogrula()

    @property
    def galibiyet_orani(self):
        return (self.galibiyet / self.oynanan_mac * 100) if self.oynanan_mac else 0.0

    @classmethod
    def satirdan(cls, satir: dict):
        return cls(ad_soyad=satir["ad_soyad"], kulup_no=satir["kulup_no"], elo_puan=satir["elo_puan"],
                   katilim_durumu=satir["katilim_durumu"], player_id=satir["player_id"],
                   kayit_tarihi=satir["kayit_tarihi"])
