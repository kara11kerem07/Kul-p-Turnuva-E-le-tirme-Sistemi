"""Turnuva modeli."""
from dataclasses import dataclass
from datetime import datetime

TURNUVA_TURLERI = ("İsviçre Sistemi", "Lig Usulü")
TURNUVA_DURUMLARI = ("Hazırlanıyor", "Devam Ediyor", "Tamamlandı")


@dataclass
class Turnuva:
    turnuva_adi: str
    turnuva_turu: str = "İsviçre Sistemi"
    toplam_tur: int = 5
    aciklama: str = ""
    baslangic_tarihi: str = ""
    durum: str = "Hazırlanıyor"
    tournament_id: int | None = None
    arsiv: int = 0

    def __post_init__(self):
        if not self.baslangic_tarihi:
            self.baslangic_tarihi = datetime.now().strftime("%Y-%m-%d")

    def dogrula(self):
        if not str(self.turnuva_adi or "").strip():
            raise ValueError("Turnuva adı boş bırakılamaz.")
        if self.turnuva_turu not in TURNUVA_TURLERI:
            raise ValueError("Geçersiz turnuva türü.")
        try:
            t = int(self.toplam_tur)
        except (TypeError, ValueError):
            raise ValueError("Tur sayısı tam sayı olmalıdır.")
        if not 1 <= t <= 50:
            raise ValueError("Planlanan tur sayısı 1 ile 50 arasında olmalıdır.")
        if self.durum not in TURNUVA_DURUMLARI:
            raise ValueError("Geçersiz turnuva durumu.")
        return True

    @classmethod
    def satirdan(cls, s: dict):
        return cls(turnuva_adi=s["turnuva_adi"], turnuva_turu=s["turnuva_turu"], toplam_tur=s["toplam_tur"],
                   aciklama=s["aciklama"] or "", baslangic_tarihi=s["baslangic_tarihi"], durum=s["durum"],
                   tournament_id=s["tournament_id"], arsiv=s["arsiv"])
